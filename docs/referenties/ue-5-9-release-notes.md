# UE 5.9 voor Robot Roguelite

Gelezen op 15 dec 2026. Bronnen: de [aankondiging van Epic](https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available) (10 dec 2026), de [volledige release notes](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes) en de pagina [Unreal MCP in Unreal Editor](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor). Wat Epic experimenteel of beta noemt, staat er zo bij. Experimenteel betekent bij Epic: niet klaar voor productie, en de API kan nog veranderen.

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
| Nu | MCP-tips | Experimenteel | Claude Code stopt na ongeveer 120 seconden te wachten. Lange calls, zoals een testrun via de `AutomationTestToolset`, opsplitsen of met een progress-token sturen | Meenemen in `/ue-build-test` |
| 2 | Fix voor overlappende warp-notifies | In de plugin die we gebruiken | Een combo-montage kan nu veilig meerdere warp-vensters op verschillende tracks hebben | Gewoon gebruiken |
| 2 | Visual Logger `UE_VLOG_WORLDTEXT` en direct tekenen | Visual Logger stabiel, DebugDraw experimenteel | Hitdetectie-traces, raakvensters en de input buffer zichtbaar maken tijdens het spelen, terug te spoelen in de Rewind Debugger | Gebruiken voor het debuggen van de combo |
| 3 | Socket als warp-punt | In de plugin | De vuist (een socket) komt op het doelwit uit in plaats van het hele personage op vaste 90 cm. Past bij contextuele aanvallen met elk een ander bereik | Bekijken bij de contextuele aanvalskeuze. Onze geteste `ComputeWarpPoint` blijft voorlopig de basis. |
| 3 | Score per doelwit als tekst in de wereld | Stabiel | Zien waarom een pop gekozen wordt (hoek, afstand) | Gebruiken |
| 4 | Warp-doel vastleggen bij het begin van het warp-venster | In de plugin | Bewegende vijanden: de warp mikt waar de vijand staat als de uitval begint, niet waar hij stond bij de druk op de knop | Testen zodra vijanden bewegen |
| 4 | Socket-warp voor gepaarde counters | In de plugin | De hand van de speler sluit aan op de arm van de aanvaller, zonder Contextual Animation | Meenemen in de keuze Contextual Animation tegenover Motion Warping op beide personages |
| 4 | StateTree: completion-status, geforceerde transities, grafiekweergave | Geen experimenteel label in de notes | Vijand-AI is leesbaarder en een aanvalstoken intrekken kan met één geforceerde transitie | Weegt mee in de keuze StateTree of Behavior Tree. Ik zou nu voor StateTree kiezen. |
| 4 | In-world widgets die mengen met de scène | Experimenteel | De waarschuwing boven het hoofd van een vijand ziet er beter uit | Eerst een gewone widget of Niagara-effect, dit later proberen |
| 6 | Common UI input routing | Beta | Upgradekeuze tussen levels met de controller, zonder zelf inputmodi te beheren | Gebruiken voor de menu's tussen levels |
| 6 | UI-toolsets voor Unreal Assistant en MCP | Experimenteel | Claude kan het upgradescherm opbouwen en focusproblemen in een draaiende game vinden | Proberen |
| 6 | PerfToolset, Insights MCP, Memory Insights per actor | Experimenteel (Memory Insights stabiel) | Claude kan zelf een profiel maken met veel vijanden op de laptop met 4 GB en wijzen naar de asset die het probleem geeft | Gebruiken voor de performancecheck van de eerste echte arena |
| 7 | Mutable (uit beta) | Stabiel | De robotmens als één Customizable Object: per onderdeel een parameter (mens, kapot, robot v1, v2), samengevoegd tot één mesh (minder draw calls dan losse onderdelen), menselijke delen onder pantser wegknippen, en via Anim Class-nodes een andere animatieset per niveau | De belangrijkste vondst voor dit project. Kandidaat naast de gewone aanpak met losse meshes (Leader Pose). Vraagt een proef in fase 7. |
| 7 | UAF | Experimenteel | De toekomst van Motion Matching en Chooser | Niet op bouwen. Fase 7 blijft op de gewone Animation Blueprint met Pose Search. Opnieuw bekijken als UAF niet meer experimenteel is. |
| 7 | Quads behouden, modeling tools | Stabiel | Placeholder-robotonderdelen in de editor aanpassen | Handig, geen keuze nodig |
| 8 | GAS-fixes | Stabiel | Minder fouten bij stapelbare effecten en cues | Niets te doen |
| 4–10 | Markerless Motion Capture | Beta, gratis | Zelf een counter, takedown of baasbeweging opnemen met één camera en naar Manny retargeten, in plaats van een pack te kopen | Idee om te proberen. Niet nagekeken of het resultaat schoon genoeg is voor root motion. |
| 10 | GaiA / Guided Animation | Experimenteel | Staat al in `hulpmiddelen.md` voor eigen baasanimaties | Niet nagekeken welke GPU Kimodo nodig heeft. Met 4 GB VRAM is dat een open vraag. |

## Niet relevant voor dit project

- Gaussian Splats, Dynamic Wind en de Nanite-verbeteringen: we vermijden Nanite-zware content vanwege de 4 GB VRAM.
- Stochastic PCSS: alleen nuttig met dynamische schaduwen. De arena's krijgen baked lighting. Over Lightmass zelf staat niets nieuws in de notes.
- Web als platform: experimenteel, alleen mobiele renderer. Geen goede match voor een actiegame met veel vijanden. De open vraag "pc of console" verandert hierdoor niet.
- Mass Characters: bedoeld voor honderden personages. Een arena met een paar tientallen vijanden kan gewoon met Pawns.
- Lore: Git met LFS blijft.
- MetaHuman Animator, OpenXR, nDisplay, Movie Render Graph, Composure: niet voor deze game.
- Contextual Animation: geen wijzigingen gevonden in de notes van 5.9.

## Controles op het project

- Python 3.13 en VS 2022 17.14 als minimum: fase 1 is al op 5.9 gebouwd en `fase1_assets.py` liep, dus de laptop voldoet.
- De MCP-plugins staan in het `.uproject` alleen voor de editor. Een MCP-server in een gecookte build vraagt eigen werk en moet uit Shipping blijven. Dat is nu niet nodig.

Wat hieruit in de planning komt, staat in [`../hulpmiddelen.md`](../hulpmiddelen.md#nieuw-in-ue-59-en-bruikbaar-voor-ons) en in de tabel "Hulpmiddelen per fase" van [`../projectomschrijving.md`](../projectomschrijving.md#hulpmiddelen-per-fase). Jonas koos op 15 dec 2026 om Mutable als kandidaat voor fase 7 op te nemen.
