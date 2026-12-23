# UE 5.9 voor Robot Roguelite

Gelezen op 15 dec 2026. Bronnen: de [aankondiging van Epic](https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available) (10 dec 2026), de [volledige release notes](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes) en de pagina [Unreal MCP in Unreal Editor](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor). Wat Epic experimenteel of beta noemt, staat er zo bij. Experimenteel betekent bij Epic: niet klaar voor productie, en de API kan nog veranderen.

> Werkregel (Jonas, 15 dec 2026): experimentele functies en AI-functies negeren we niet omdat ze experimenteel zijn. Veel van 5.9 gaat over AI en is voor dit project juist van toepassing. We gebruiken ze waar ze helpen, houden een terugweg open (een aparte map, branch of plugin die je weer uitzet) en testen ze voor we erop steunen. Raadpleeg dit document telkens voor je iets bouwt.

## Samenvatting

UE 5.9 draait vooral om werken in de editor met AI-agents en Python. Daarnaast komen er een nieuwe animatieruntime, een paar kleine maar nuttige verbeteringen aan Motion Warping, en Mutable komt uit beta.

### AI-agents en Python

- Python bereikt veel meer van de editor: audio, MetaSounds, modeling, physics, Niagara, materialen, PCG, netwerk, UI, Sequencer en animatie. Lange bewerkingen kun je afwachten zonder dat de editor bevriest. Python is nu versie 3.13; 3.11 is weg.
- Unreal MCP (experimenteel) start automatisch met de editor en houdt de verbinding na een herstart. Agents krijgen screenshots van de viewport en nieuwe toolsets:
  - Performance: PerfToolset koppelt CPU-statistieken en de GPU-profiler aan de assets die de kosten veroorzaken, en een aparte MCP-server voor Unreal Insights kan zelf traces starten, stoppen en lezen.
  - Productie: source control, World Partition en Data Layers, Game Features, Input, Navigation, MetaSounds, texture graphs en media.
  - UI: UMG-, MVVM- en Common UI-widgets bouwen, uitleggen en focus- of inputproblemen debuggen in een draaiende game.
  - Fab: de Fab-catalogus doorzoeken, je eigen bibliotheek bekijken en gratis of gekochte packs in het project installeren.
- Een MCP-server kan ook in een gecookte build draaien. Alleen tools met de tag `AIRuntimeCallable` zijn daar beschikbaar.
- Unreal Assistant (vroeger Epic Developer Assistant) kan een externe agent zoals Claude Code in een paneel van de editor draaien (experimenteel, standaard uit).
- Unreal Canvas (experimenteel) maakt beelden, meshes en video met je eigen modelsleutels. Epic betaalt de modellen niet; de kosten zijn voor jou.

### Animatie en personages

- Unreal Animation Framework (UAF), experimenteel: een nieuwe animatieruntime waarin Motion Matching, Chooser, StateTree, montages en layer stacks opnieuw gebouwd zijn, met een nieuwe Anim Tree-editor. Het is een eerste blik op hoe animatie in Unreal later werkt.
- GaiA / Guided Animation, experimenteel: animaties genereren in Sequencer met NVIDIA Kimodo, via tekst, een spline of sleutelposes. De release notes noemen de plugin GaiA, de aankondiging Guided Animation.
- Motion Warping (de plugin die fase 1 al gebruikt):
  - een socket mag nu het warp-punt zijn (eerder viel een socketnaam stil terug op niets);
  - een nieuwe offsetrichting `VectorFromTargetToOwner2D`;
  - een optie om het warp-doel vast te leggen bij het begin van het warp-venster, in plaats van op het moment dat de code het doel zet;
  - negatieve offsets werken nu;
  - warp-notifies die elkaar overlappen op verschillende tracks werden genegeerd, dat is opgelost.
- Mutable (character customization) is uit beta. Nieuw: Anim Class-nodes (een andere Animation Blueprint per configuratie), conditionele en booleaanse nodes, meshes wegknippen met bollen, dozen en capsules, overlay-materialen per slot, en scripting via Python en MCP met een eigen plugin met agent-skills.
- Skeletal meshes behouden bij import hun quads (optie Retain Polygons).
- MetaHuman Animator kan volledig door een script of agent draaien. Markerless Motion Capture (beta, gratis op Fab, Windows, één acteur, vaste camera) maakt van één video een animatie voor het hele lichaam en is nauwkeuriger geworden.

### Gameplay-framework

- StateTree meldt per toestand en taak of die klaar is, kan geforceerd naar een toestand springen zonder de instapvoorwaarden te checken, en krijgt een nieuwe grafiekweergave.
- Visual Logger: nieuwe macro `UE_VLOG_WORLDTEXT` voor tekst op een plek in de wereld, en vormen kunnen meteen in de viewport getekend worden zonder opname. De nieuwe DebugDraw-plugin (experimenteel) tekent debugvormen na de postprocessing, zodat hun kleuren kloppen.
- Common UI (beta): widgets zetten zelf de juiste Enhanced Input-modus aan en uit, met diagnose van focus en een optionele aparte inputthread voor gamepads.
- UMG (experimenteel): widgets in de wereld mengen nu correct met de scène (diepte en velocity), en view models erven door naar child-widgets.
- Mass Characters en Mass-animatie (experimenteel) voor grote menigten.
- Kleine fixes in GAS: overflow-effecten van stapelbare Gameplay Effects en looping Gameplay Cues.

### Rendering en platformen

- Gaussian Splats (experimenteel), snellere Nanite-culling, Dynamic Wind voor Nanite-vegetatie (experimenteel).
- Stochastic PCSS voor zachte schaduwen van directionele lichten: sneller dan de oude methode en standaard op schaduwkwaliteit Low en Medium. Verder kleine optimalisaties aan Lumen en virtual shadow maps.
- Web als doelplatform via WebAssembly en WebGPU (experimenteel, alleen met een source build, met de mobiele renderer).
- Android-gestures, OpenXR-ankers (beta).

### Overig

- Lore-plugin (experimenteel): Epic's eigen open-source versiebeheer in de editor.
- Memory Insights toont nu elke actor die een package gebruikt.
- Windows: Visual Studio 2022 17.14 is het minimum, VS 2026 met MSVC 14.50 wordt aangeraden.
- Nieuwe EULA: je mag de broncode van de engine meeleveren met je project.

## Wat we kunnen gebruiken, per roadmapfase

| Fase | Wat | Status | Wat het oplevert | Advies |
|---|---|---|---|---|
| Nu | FabToolset in Unreal MCP | Experimenteel | Claude kan Jonas' Fab-bibliotheek doorzoeken in de editor, in plaats van de omweg via de browser | Eerst met `list_toolsets` kijken of hij in AllToolsets zit. Installeren blijft Jonas' ja. |
| Nu | Doodle: tekenen op de viewport | Experimenteel | Jonas kan in de editor op de scène tekenen om Claude te tonen wat hij bedoelt; de tekening wordt als world bookmark bewaard | Aanzetten en gebruiken bij level- en combatwerk |
| Nu | Unreal Assistant met Claude Code als externe agent | Experimenteel | Claude Code in een paneel van de editor, met deep links naar de nodes die het aanpaste | Proberen naast de terminal |
| Nu | Unreal Canvas | Experimenteel | Conceptart van de robotmens per niveau en placeholder-meshes, met de bestaande assets en camera als referentie | Gebruiken voor conceptwerk. Werkt met eigen modelsleutels, dus kosten vragen Jonas' ja |
| Nu | MCP-tips | Experimenteel | Claude Code stopt na ongeveer 120 seconden te wachten. Lange calls, zoals een testrun via de `AutomationTestToolset`, opsplitsen of met een progress-token sturen | Meenemen in `/ue-build-test` |
| 2 | Fix voor overlappende warp-notifies | In de plugin die we gebruiken | Een combo-montage kan nu veilig meerdere warp-vensters op verschillende tracks hebben | Gewoon gebruiken |
| 2 | Visual Logger `UE_VLOG_WORLDTEXT` en direct tekenen | Visual Logger stabiel, DebugDraw experimenteel | Hitdetectie-traces, raakvensters en de input buffer zichtbaar maken tijdens het spelen, terug te spoelen in de Rewind Debugger | Gebruiken voor het debuggen van de combo |
| 3 | Socket als warp-punt | In de plugin | De vuist (een socket) komt op het doelwit uit in plaats van het hele personage op vaste 90 cm. Past bij contextuele aanvallen met elk een ander bereik | Bekijken bij de contextuele aanvalskeuze. Onze geteste `ComputeWarpPoint` blijft voorlopig de basis. |
| 3 | Score per doelwit als tekst in de wereld | Stabiel | Zien waarom een pop gekozen wordt (hoek, afstand) | Gebruiken |
| 4 | Warp-doel vastleggen bij het begin van het warp-venster | In de plugin | Bewegende vijanden: de warp mikt waar de vijand staat als de uitval begint, niet waar hij stond bij de druk op de knop | Testen zodra vijanden bewegen |
| 4 | Socket-warp voor gepaarde counters | In de plugin | De hand van de speler sluit aan op de arm van de aanvaller, zonder Contextual Animation | Meenemen in de keuze Contextual Animation tegenover Motion Warping op beide personages |
| 4 | StateTree: completion-status, geforceerde transities, grafiekweergave | Geen experimenteel label in de notes | Vijand-AI is leesbaarder en een aanvalstoken intrekken kan met één geforceerde transitie | Weegt mee in de keuze StateTree of Behavior Tree. Ik zou nu voor StateTree kiezen. |
| 4 | In-world widgets die mengen met de scène | Experimenteel | De waarschuwing boven het hoofd van een vijand ziet er beter uit | Gebruiken voor de waarschuwingsindicator in fase 4, met een gewone widget als terugweg |
| 6 | Common UI input routing | Beta | Upgradekeuze tussen levels met de controller, zonder zelf inputmodi te beheren | Gebruiken voor de menu's tussen levels |
| 6 | UI-toolsets voor Unreal Assistant en MCP | Experimenteel | Claude kan het upgradescherm opbouwen en focusproblemen in een draaiende game vinden | Proberen |
| 6 | PerfToolset, Insights MCP, Memory Insights per actor | Experimenteel (Memory Insights stabiel) | Claude kan zelf een profiel maken met veel vijanden op de laptop met 4 GB en wijzen naar de asset die het probleem geeft | Gebruiken voor de performancecheck van de eerste echte arena |
| 7 | Mutable (uit beta) | Stabiel | De robotmens als één Customizable Object: per onderdeel een parameter (mens, kapot, robot v1, v2), samengevoegd tot één mesh (minder draw calls dan losse onderdelen), menselijke delen onder pantser wegknippen, en via Anim Class-nodes een andere animatieset per niveau | De belangrijkste vondst voor dit project. Kandidaat naast de gewone aanpak met losse meshes (Leader Pose). Vraagt een proef in fase 7. |
| 2–7 | UAF | Experimenteel | De volgende animatieruntime van Unreal, met Motion Matching, Chooser, StateTree en montages. Root motion is er een kernfunctie en bijna alle animatiekosten draaien buiten de game thread | Proef gedaan en geslaagd. Beslist: nu nog niet overstappen, later wel. Zie [UAF voor Robot Roguelite](#uaf-voor-robot-roguelite) |
| 7 | Quads behouden, modeling tools | Stabiel | Placeholder-robotonderdelen in de editor aanpassen | Handig, geen keuze nodig |
| 8 | GAS-fixes | Stabiel | Minder fouten bij stapelbare effecten en cues | Niets te doen |
| 2–10 | Markerless Motion Capture | Beta, gratis | Zelf een counter, takedown of baasbeweging opnemen met één camera en naar Manny retargeten, in plaats van een pack te kopen | Proberen zodra we een eigen counter of takedown nodig hebben. Nog niet nagekeken of het resultaat schoon genoeg is voor root motion. |
| 2–10 | GaiA / Guided Animation | Experimenteel | Animaties genereren in Sequencer met NVIDIA Kimodo. De plugins heten `AnimGenOffline` en `Kimodo` (`Engine/Plugins/Experimental/Animation`) | Jonas' eerste keuze om zelf animaties te maken (15 dec 2026); packs en template-animaties blijven daarnaast bruikbaar. Op papier haalbaar op de laptop: de tekstencoder (Llama 3 8B, afgeschermd op Hugging Face, ruim 16 GB download) mag in 4 bit in het werkgeheugen staan (ongeveer 6 GB), het bewegingsmodel is klein. Getest op 16 dec 2026: het draait op de laptop, en een gegenereerde stoot staat in de combo. Verslag: [`../specs/kimodo-proef.md`](../specs/kimodo-proef.md#verslag-en-advies). |

## UAF voor Robot Roguelite

Jonas wil UAF gebruiken. Wat we erover weten, uit de release notes van 5.9 en [Epic's UAF-FAQ](https://dev.epicgames.com/community/learning/knowledge-base/nWWx/unreal-engine-unreal-animation-framework-uaf-faq) (geschreven bij 5.6):

- UAF moet op termijn de Animation Blueprint vervangen. De twee bestaan lang naast elkaar.
- Bijna alle kosten van een geanimeerde mesh draaien op worker threads, niet op de game thread. Dat telt voor een arena vol vijanden op een laptop.
- Root motion is een eigenschap van de pose die je kunt mengen en warpen. Epic noemt root motion een kernfunctie, en onze combat draait op root-motion-montages.
- Graphs kunnen op meerdere momenten in de frame draaien, bijvoorbeeld na physics voor IK-correcties.
- Werkt met de Character Movement Component, die we gebruiken.
- In 5.9 zijn Motion Matching, Chooser, StateTree, montages en layer stacks opnieuw gebouwd op UAF, met een Anim Tree-editor, een Variable Watch-venster en betere aansluiting op de Rewind Debugger.
- Aanzetten: de plugin Unreal Animation Framework en ook UAF Anim Graph (anders crasht het maken van een module, volgens het Epic-forum bij 5.6). Opbouw: een workspace, een module, en een AnimNext-component op het personage dat de module draait.
- Epic raadt UAF voorlopig af voor productie en verwacht dat het nog jaren experimenteel blijft. Het werkt vooral wat Epic intern nodig had.

Hoe we het gebruiken:

1. De lagenstapel van UAF past bij de robotprogressie: per robotniveau een laag met een eigen gang en houding, en Motion Matching met een database per niveau (fase 7).
2. Een UAF-proef loopt naast de Animation Blueprint, in een eigen map met een kind-Blueprint van het spelerspersonage. De echte combat blijft op de Animation Blueprint.
3. Wat we in UAF bouwen, houden we klein en los van de C++-combatlogica. `URRCombatComponent` stuurt montages aan en weet niet welke animatieruntime ze afspeelt.

### Uitkomst van de proef (15 dec 2026)

De eerste vraag was: speelt `AM_Attack_01` met zijn warp-venster op een UAF-personage zoals op het gewone? Ja. Het volledige verslag staat in [`../specs/uaf-proef.md`](../specs/uaf-proef.md). In het kort:

- Montages, Motion Warping, anim notifies en `URRCombatComponent` werken ongewijzigd. Het UAF-personage volgt tot op de centimeter hetzelfde pad naar de pop. De 13 bestaande tests blijven groen, en dezelfde zes combat-tests slagen op het UAF-personage (23 tests in totaal).
- Dat het zo makkelijk gaat, komt doordat UAF in 5.9 montages nog over de oude route laat lopen: een kale `UAnimInstance` op de mesh speelt de montage, UAF maakt alleen de houding. Voor montages levert UAF dus nog niets op wat de Animation Blueprint niet heeft.
- Wat ontbreekt tegenover `ABP_Unarmed`: voet-IK, springen en vallen, en het overslaan van personages buiten beeld. Lagen, Motion Matching en Chooser op UAF zijn niet getest.
- Performance met 50 personages: geen verschil in framerate (de GPU is de grens). Op de CPU is UAF ongeveer even duur als een Animation Blueprint die hetzelfde doet, en ruim twee keer zo duur voor personages buiten beeld, omdat het UAF-systeem daar gewoon doorrekent. Het videogeheugen is gelijk.
- Valkuil: een invoervariabele bereikt de anim tree alleen als het Shared Variables-asset ook aan het systeem gekoppeld is. Zonder die koppeling gaat het stil mis.

Advies: niet overstappen in fase 2 of 3. De combat blijft tot en met fase 5 op de Animation Blueprint, het proefpersonage en zijn tests lopen mee bij elke fase en elke engine-update, en een tweede proef in fase 7 bereidt de overstap voor.

Beslissing van Jonas (15 dec 2026): we stappen nu nog niet over op UAF, later wel. Het moment ligt nog niet vast.

## Niet relevant voor dit project

- Gaussian Splats, Dynamic Wind en de Nanite-verbeteringen: we vermijden Nanite-zware content vanwege de 4 GB VRAM.
- Stochastic PCSS: alleen nuttig met dynamische schaduwen. De arena's krijgen baked lighting. Over Lightmass zelf staat niets nieuws in de notes.
- Web als platform: experimenteel, alleen mobiele renderer. Geen goede match voor een actiegame met veel vijanden. De open vraag "pc of console" verandert hierdoor niet.
- Mass Characters: bedoeld voor honderden personages. Een arena met een paar tientallen vijanden kan gewoon met Pawns.
- Lore: Git met LFS blijft.
- MetaHuman Animator, OpenXR, nDisplay, Movie Render Graph, Composure: niet voor deze game.
- Contextual Animation: geen wijzigingen gevonden in de notes van 5.9.

## Aangezet in het project (15 dec 2026)

Pluginnamen zoals ze in de engine staan (`Engine\Plugins`). Alles hieronder is experimenteel, behalve Mutable.

| Plugin | Pad | In het `.uproject` |
|---|---|---|
| `UAF` (Unreal Animation Framework, vroeger AnimNext) | `Experimental/UAF/UAF` | aan |
| `UAFAnimGraph` | `Experimental/UAF/UAFAnimGraph` | aan (zonder deze crasht het maken van een module) |
| `UAFAnimNode` | `Experimental/UAF/UAFAnimNode` | aan |
| `UAFLayering` | `Experimental/UAF/UAFLayering` | aan, voor een laag per robotniveau |
| `UAFWarping` | `Experimental/UAF/UAFWarping` | aan, warping binnen UAF, nodig voor de combat-proef |
| `UAFChooser` | `Experimental/UAF/UAFChooser` | aan |
| `UAFPoseSearch` (Motion Matching) | `Experimental/UAF/UAFPoseSearch` | aan |
| `UAFStateTree` | `Experimental/UAF/UAFStateTree` | aan |
| `UAFMirroring`, `UAFDefaultNotifies` | `Experimental/UAF/...` | komen mee als afhankelijkheid |
| `Mutable` | `Mutable` | aan (stabiel sinds 5.9) |
| `DebugDraw` | `Experimental/DebugDraw` | aan, alleen editor |
| `Doodle` | `Experimental/Doodle` | aan, alleen editor |
| `AnimGenOffline` | `Experimental/Animation/AnimGenOffline` | aan sinds 16 dec 2026, alleen editor: Guided Animation in Sequencer |
| `Kimodo` | `Experimental/Animation/Kimodo` | aan sinds 16 dec 2026, alleen editor: de generator. Trekt `PythonMLPackages` mee, dat bij de eerste start PyTorch installeert |
| `PerfToolset`, `MutableAgentSkills` | `Experimental/Toolsets/...` | stonden al aan via `AllToolsets` |
| `FabToolset` | module in `Fab` | staat al aan: de Fab-plugin is standaard aan. Werkt pas na aanmelden bij Fab; Jonas is sinds 16 dec 2026 aangemeld |

Niet aangezet: `UAFControlRig`, `UAFMass`, `UAFACLPlugin`, `UAFAnimGen`, `UAFSharedAssets` en `MoverAnimNext` (we gebruiken geen Mass of Mover). De proef van 15 dec 2026 had geen van deze nodig; `UAFControlRig` komt erbij voor de voet-IK in de tweede proef. Unreal Insights MCP is geen editorplugin maar een los programma, `Engine/Binaries/Win64/UnrealInsightsMCP.exe`. Het staat nog niet in `.mcp.json`; dat komt bij de performancecheck van fase 6.

In de engine gevonden op 23 dec 2026, niet uit de release notes (verslag: [`../specs/animatieplugins-proef.md`](../specs/animatieplugins-proef.md)):

- AnimGen, experimenteel (`Experimental/Animation/AnimGen`, met `UAFAnimGen` voor UAF): een netwerk dat je traint op eigen animaties en dat tijdens het spelen elk frame de houding van het personage bepaalt. Niet hetzelfde als Guided Animation. In een apart project getest: de plugin laadt en trainen werkt vanuit Python. Niet aangezet in het Game-project.
- IK Retargeter: `IKRetargetBatchOperation.auto_generate_retarget_assets` (experimenteel) zet vanuit Python de IK Rigs en de retargeter tussen twee meshes op, zoals de knop Auto Generate Retargeter. De op Root Motion maakt root motion uit het bekken, voor animaties zonder root-bot.

Nagekeken op 16 dec 2026 (zie [`../audit-2026-12-16.md`](../audit-2026-12-16.md)): elke plugin uit deze tabel staat in de engine, wordt gemount, laadt zijn module en staat in `PluginToolset.ListEnabledPlugins` van de draaiende editor. `StateTree`, `GameplayStateTree`, `PoseSearch` en `Chooser` staan niet in het `.uproject` maar laden mee met de UAF-plugins. `GameplayAbilities` en `CommonUI` laden alleen in de editor, via `AllToolsets`.

Build geslaagd en 13 van 13 Automation Tests groen met deze plugins aan. De testrun laadt alle plugins zonder fouten. Sinds de UAF-proef zijn het 23 tests.

## Controles op het project

- Python 3.13 en VS 2022 17.14 als minimum: fase 1 is al op 5.9 gebouwd en `fase1_assets.py` liep, dus de laptop voldoet.
- De MCP-plugins staan in het `.uproject` alleen voor de editor. Een MCP-server in een gecookte build vraagt eigen werk en moet uit Shipping blijven. Dat is nu niet nodig.

Wat hieruit in de planning komt, staat in [`../hulpmiddelen.md`](../hulpmiddelen.md#nieuw-in-ue-59-en-bruikbaar-voor-ons) en in de tabel "Hulpmiddelen per fase" van [`../projectomschrijving.md`](../projectomschrijving.md#hulpmiddelen-per-fase). Jonas koos op 15 dec 2026 om Mutable als kandidaat voor fase 7 op te nemen.
