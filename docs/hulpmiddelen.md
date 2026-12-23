# Hulpmiddelen per fase

Repo's, Claude Code-tools, assets, engine-plugins en documentatie voor Robot Roguelite in UE 5.9. Gebaseerd op Jonas' overzicht "Hulpmiddelen voor de robot-roguelite (UE 5.9)" van 15 dec 2026, nagekeken op dezelfde dag. De roadmap in [`projectomschrijving.md`](projectomschrijving.md#hulpmiddelen-per-fase) verwijst hiernaar.

Vuistregels: eerst wat gratis en ingebouwd is. Betaalde packs zijn referentie en worden pas gekocht als Jonas dat beslist. Code uit GPL-repo's of repo's zonder licentie lezen we, maar kopiëren we niet. Grote downloads (Game Animation Sample, Paragon) gebeuren pas na Jonas' akkoord, omdat de laptop maar 4 GB videogeheugen heeft.

## Wat er al staat (15 dec 2026)

| Wat | Stand |
|---|---|
| Unreal MCP in de editor | Plugins `ModelContextProtocol` en `AllToolsets` staan aan in het `.uproject` (alleen editor). De server start mee met de editor op `http://127.0.0.1:8000/mcp`, zie `.mcp.json`. Een tweede editor krijgt `-ModelContextProtocolPort=8001`. |
| Epic's Claude Code-plugin `unreal-engine-skills-for-claude-code` | Staat in `.claude/settings.json` onder `enabledPlugins`, uit de officiële marketplace `claude-plugins-official`. Wie het project vertrouwt, krijgt de vraag om hem te installeren. De SessionStart-hook van de plugin vraagt bash; op Windows levert Git Bash die. |
| Guard op binaire assets | `.claude/hooks/protect-assets.mjs` blokkeert tekstbewerkingen op `.uasset`, `.umap` en de gegenereerde mappen. Hij houdt ook de builders aan hun kant: `ue-blueprint-builder` schrijft niet in `Source/`, `ue-cpp-builder` niet in `Content/`. |
| Testpoort bij afronden | `.claude/hooks/test-gate.mjs` (Stop-hook). Zijn er niet-gecommitte C++-wijzigingen die nieuwer zijn dan het laatste testrapport, of was dat rapport rood, dan moet Claude eerst `Tools/build-and-test.ps1` draaien of uitdrukkelijk zeggen waarom dat niet kan. De hook bouwt zelf niets: een build duurt minuten en botst met een open editor. Dezelfde poort geldt voor `ue-cpp-builder` (SubagentStop). |
| Testcheck op nieuwe code | `.claude/hooks/test-check.mjs` (PostToolUse). Na een wijziging aan een `.cpp` in `Source/RobotRoguelite` waarschuwt hij als geen enkel testbestand de bijhorende header include't. Wie bewust geen test schrijft, zet `// Geen eigen test: <reden>` in de `.cpp`. |
| Build en tests | `Tools/build-and-test.ps1` en de skill `/ue-build-test`. In de open editor kan het ook via de MCP-toolset `AutomationTestToolset`. |
| Subagents | `.claude/agents/`: `ue-cpp-builder` en `ue-blueprint-builder` (Opus) bouwen, `ue-qa-reviewer` (Fable, leest alleen) controleert elke ronde en vervangt `ue-cpp-reviewer`. De hoofdsessie op Fable schrijft de spec en doet de audit. Zie [`werkwijze-agents.md`](werkwijze-agents.md). |

Let op bij de Epic-plugin en de MCP-server: Claude krijgt daarmee brede toegang tot de draaiende editor, ook om Python uit te voeren. Commit daarom voor een lange MCP-sessie, zodat elke wijziging terug te draaien is.

## Nieuw in UE 5.9 en bruikbaar voor ons

Uit de [release notes van 5.9](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes) en de [aankondiging](https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available), gelezen op 15 dec 2026. De volledige samenvatting staat in [`referenties/ue-5-9-release-notes.md`](referenties/ue-5-9-release-notes.md). Niets hiervan is al getest; het komt uit de documentatie. Experimentele en AI-functies tellen gewoon mee (Jonas, 15 dec 2026): we gebruiken ze waar ze helpen, met een terugweg, en testen ze voor we erop steunen. Raadpleeg de samenvatting voor je iets bouwt. Experimenteel betekent bij Epic: niet klaar voor productie, en de API kan nog veranderen.

| Fase | Wat | Status | Wat het oplevert |
|---|---|---|---|
| Nu | FabToolset in Unreal MCP | Experimenteel | Claude kan Jonas' Fab-bibliotheek in de editor doorzoeken en packs installeren, zonder de omweg via de browser. Nagekeken op 16 dec 2026: de toolset staat in `list_toolsets`, en `SearchFabMyLibrary` leest Jonas' bibliotheek. De editor start buiten de launcher en krijgt geen Epic-aanmelding mee; Jonas heeft daarom één keer aangemeld via `fab_sign_in`, dat de browser opent. Meldt de tool ooit weer "Not signed in to Fab", dan moet dat opnieuw. Een pack toevoegen blijft Jonas' ja. |
| Nu | Doodle (tekenen op de viewport), Unreal Assistant met Claude Code als externe agent, Unreal Canvas voor conceptart van de robotmens | Experimenteel | Jonas toont Claude met een tekening wat hij bedoelt; Claude werkt in een editorpaneel; conceptart per robotniveau. Canvas werkt met eigen modelsleutels, dus kosten vragen Jonas' ja. |
| Nu | Time-out van MCP-calls | | Claude Code wacht ongeveer 120 seconden op een call. Lange calls, zoals een testrun via `AutomationTestToolset`, splitsen of met een progress-token sturen. |
| 2 | Motion Warping: overlappende warp-notifies op verschillende tracks werken nu | Plugin die we al gebruiken | Een combo-montage kan meerdere warp-vensters hebben. |
| 2–3 | Visual Logger: `UE_VLOG_WORLDTEXT` en vormen meteen in de viewport tekenen | Visual Logger stabiel, de DebugDraw-plugin experimenteel | Hit-traces, raakvensters, de input buffer en de score per doelwit zichtbaar tijdens het spelen, terug te spoelen in de Rewind Debugger. |
| 3–4 | Motion Warping: een socket als warp-punt, offsetrichting `VectorFromTargetToOwner2D`, negatieve offsets | Plugin | De vuist komt op het doelwit uit in plaats van het personage op vaste afstand; past bij contextuele aanvallen met elk een ander bereik en bij gepaarde counters. `RRCombatTargeting::ComputeWarpPoint` blijft de basis zolang die volstaat. |
| 4 | Motion Warping: warp-doel vastleggen bij het begin van het warp-venster | Plugin | Bij bewegende vijanden mikt de warp op waar de vijand staat als de uitval begint. |
| 4 | StateTree: completion-status per toestand en taak, geforceerde transities, nieuwe grafiekweergave | Geen experimenteel label | Maakt StateTree de voorkeur voor de vijand-AI; een aanvalstoken intrekken kan met één geforceerde transitie. Fase 4 koos een brein in C++; StateTree bekijken we opnieuw in fase 8 (Jonas, 23 dec 2026). |
| 4 | UMG: in-world widgets die met de scène mengen | Experimenteel | Mooiere waarschuwing boven een vijand. Gebruiken in fase 4, met een gewone widget als terugweg. |
| 6 | Common UI: input routing | Beta | Het upgradescherm tussen levels zet zelf de juiste Enhanced Input-modus voor de controller. Unreal Assistant en MCP kunnen widgets bouwen en focusproblemen in een draaiende game zoeken (experimenteel). |
| 6 | PerfToolset, Unreal Insights MCP, Memory Insights per actor | Experimenteel (Memory Insights stabiel) | Claude kan zelf een profiel van een arena vol vijanden maken op de laptop en wijzen naar de asset die het probleem geeft. |
| 7 | Mutable (character customization) is uit beta | Stabiel | Kandidaat voor de modulaire robotonderdelen: één Customizable Object met een parameter per onderdeel, samengevoegd tot één mesh, menselijke delen onder pantser wegknippen (clipping met bollen, dozen, capsules), een andere Animation Blueprint per niveau via Anim Class-nodes, en scripting via Python en MCP. Tegen losse meshes met Leader Pose af te wegen met een proef in fase 7. |
| 2–7 | Unreal Animation Framework (UAF) | Experimenteel | Nieuwe animatieruntime met Motion Matching, Chooser, StateTree, montages en layer stacks; root motion als kernfunctie en de animatiekosten buiten de game thread. Jonas wil het gebruiken. De proef van 15 dec 2026 slaagde: `AM_Attack_01` met zijn warp-venster, de C++-combatlogica en de combat-tests werken ongewijzigd op een UAF-personage. Beslist door Jonas: nu nog niet overstappen, later wel. De combat blijft voorlopig op de Animation Blueprint, het proefpersonage en zijn tests lopen mee, en een tweede proef in fase 7 (laag per robotniveau, voet-IK, springen) bereidt de overstap voor. Zie de [UAF-proef](specs/uaf-proef.md). |
| 7 | Skeletal meshes behouden quads (Retain Polygons) | Stabiel | Placeholder-robotonderdelen makkelijker in de editor aanpassen. |
| 2–10 | MetaHuman Markerless Motion Capture | Beta, gratis op Fab, Windows | Zelf een slag, counter, takedown of baasbeweging opnemen met één camera en naar Manny retargeten, in plaats van een pack te kopen. Jonas wil het gebruiken (15 dec 2026). Eén acteur per opname. Nog niet nagekeken of het resultaat bruikbaar is voor root motion. Zie [Eigen animaties maken](#eigen-animaties-maken). |
| 2–10 | GaiA / Guided Animation met NVIDIA Kimodo | Experimenteel | Jonas' eerste keuze om zelf animaties te maken (15 dec 2026): aanvallen, reacties, later de gebroken gang van level 1 en de baas. De plugins zitten in de engine; het model en zijn tekstencoder komen van Hugging Face. Op papier past het op de laptop, krap in het werkgeheugen. Zie [Eigen animaties maken](#eigen-animaties-maken). |

Niet voor ons: Gaussian Splats, Dynamic Wind en de Nanite-verbeteringen (we vermijden Nanite-zware content), web als platform (experimenteel en alleen de mobiele renderer), Mass Characters (voor honderden personages), de Lore-plugin (Git met LFS blijft) en Stochastic PCSS (de arena's krijgen baked lighting). Over Contextual Animation en Lightmass staat niets nieuws in de notes.

De laptop voldoet aan de nieuwe minimumeisen (Python 3.13, Visual Studio 2022 17.14): fase 1 is al op 5.9 gebouwd en `fase1_assets.py` liep.

## Claude Code: MCP, skills en plugins

| Wat | Licentie | Keuze |
|---|---|---|
| [Epic Unreal Engine Skills-plugin](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin) | MIT, gratis | In gebruik. Eerste keuze boven community-servers. |
| Unreal MCP en Unreal Assistant (ingebouwd in 5.9, experimenteel) | Gratis | MCP in gebruik. Unreal Assistant (vroeger Epic Developer Assistant) koppelt een AI-tool aan de editor; voor ons doet de MCP-server hetzelfde. Zie [Unreal MCP in de editor](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor). |
| [quodsoler/unreal-engine-skills](https://claudemarketplaces.com/skills/quodsoler/unreal-engine-skills) | Niet nagekeken | Naslag. Pas installeren met Jonas' ja (CLAUDE.md, find-skills), en dan alleen `ue-cpp-foundations` en `ue-gameplay-abilities`. |
| [runreal/unreal-mcp](https://github.com/runreal/unreal-mcp), [unreal-engine-mcp (PyPI)](https://pypi.org/project/unreal-engine-mcp/), [unrealmcp (PyPI)](https://pypi.org/project/unrealmcp/) | MIT / deels betaald | Niet nodig naast Epic's eigen server. Alleen als die hapert. |

## Open-source repo's en voorbeeldprojecten

| Repo | Wat erin zit | Licentie | Fase |
|---|---|---|---|
| [Tom Looman, Action Roguelike](https://tomlooman.com/unreal-engine-sample-game-action-roguelike/) | C++-roguelike: abilities, buffs, melee-AI, pooling, significance manager | Geen licentiebestand. Volgens de README mag je de code en content gebruiken voor je eigen Unreal-game; alleen de Paragon-assets zijn beperkt. We nemen patronen over in eigen code, met bronvermelding. Zie [`referenties/action-roguelike.md`](referenties/action-roguelike.md). | 2, 4, 6 |
| [Lyra Starter Game](https://dev.epicgames.com/documentation/unreal-engine/lyra-sample-game-in-unreal-engine) | Epic's GAS-voorbeeld, modulaire game features | Gratis | 8, als referentie, niet als basis |
| [tranek/GASDocumentation](https://deepwiki.com/tranek/GASDocumentation) | Standaarduitleg van GAS in C++ | Gratis | Lezen voor GAS komt (7–8) |
| [EveeGomes/slash-cpp-ue5](https://github.com/EveeGomes/slash-cpp-ue5) | Motion Warping naar een doelwit vanuit C++, montages, notifies (UE 5.2) | Geen licentie gezien | 2–3, lezen |
| [kevinnewkevin/MotionCombatSystem](https://github.com/kevinnewkevin/MotionCombatSystem) | Data-gedreven melee met eigen "attack chooser" (UE 5.6) | Geen licentie | 3, idee-bron voor de contextuele aanvalskeuze |
| [georgehuan1994/Unreal-Melee-Combat-System](https://github.com/georgehuan1994/Unreal-Melee-Combat-System) | Blueprint-soulslike, combat- en state-componenten | MIT, gearchiveerd | Structuurvoorbeeld |
| [marcpages2020/CombatSystem](https://awesome.ecosyste.ms/projects/github.com%2Fmarcpages2020%2FCombatSystem) | C++-combat met focus op game feel | GPL-3.0 | Lezen, nooit kopiëren |
| [Freeflow Arena (itch)](https://jonnyrenaut.itch.io/freeflow-arena) | Speelbare Arkham-achtige game in UE5, zonder broncode | Gratis | 4–5, het gevoel vergelijken |

Er is geen sterke, actuele open-source freeflow-implementatie in C++. `URRCombatComponent` blijft de eigen weg.

## Kant-en-klare systemen (betaald, ter vergelijking)

| Product | Wat | Keuze |
|---|---|---|
| [Freeflow Combat, Game Formation](https://fab.com/listings/a51dbdb2-eb68-4d92-a5c7-f2509e6e162e) | Auto-snap targeting, counters, takedowns, 50+ animaties | De gratis demo spelen als referentie. Niet kopen. |
| [StateTree Enemy AI Kit](https://www.fab.com/listings/c6e497b5-0736-4ac4-b37d-74b3a99a5404) | 4 vijandtypes, attack tokens, StateTree (UE 5.6–5.8) | Bekijken in fase 4 als StateTree de keuze wordt |
| [Jack's Enemy Combat Systems](https://soljack.itch.io/jacks-enemy-combat-systems-for-ue) | Data-gedreven vijanden, wave manager, tokens; vanaf $20 | Goedkoop studiemateriaal voor fase 4 en 6 |
| [Wave Spawning System](https://www.fab.com/listings/d73cbdf0-18ed-4411-a418-39841a9e3cd3) | Blueprint-wavespawner | Niet nodig: de wavemanager komt in C++ |

## Eigen animaties maken

Packs en de animaties uit de template mogen, maar een deel van de animaties moeten we hoe dan ook zelf maken (Jonas, 15 dec 2026). Daarvoor dienen deze vier hulpmiddelen. Guided Animation is op 16 dec 2026 getest op de laptop (zie de tabel); de andere drie nog niet. Jonas gaf op 15 dec 2026 zijn ja voor een proef met Guided Animation na fase 2: de plugins aanzetten en de modellen downloaden. QuickMagic kopen vraagt nog zijn ja. Cascadeur staat op de desktop, maar is nog niet gestart; een betaald plan nemen vraagt zijn ja.

| Hulpmiddel | Waarvoor | Wat het vraagt | Stand |
|---|---|---|---|
| Guided Animation (GaiA) met NVIDIA Kimodo, in UE 5.9 | Een animatie genereren in Sequencer uit een beschrijving, een pad of sleutelposes. Eerste keuze voor aanvallen, reacties en later de gang per robotniveau | De plugins `AnimGenOffline` en `Kimodo` (experimenteel) staan sinds 16 dec 2026 aan in het project, alleen voor de editor. Bij de eerste start van de editor installeert `PythonMLPackages` PyTorch en de andere Python-pakketten (een paar GB). Bij het eerste gebruik downloadt Kimodo het bewegingsmodel `nvidia/Kimodo-SOMA-RP-v1.1` (283 miljoen parameters) en de tekstencoder Llama 3 8B, samen ruim 16 GB. Llama 3 is afgeschermd op Hugging Face: Jonas moet met zijn account de licentie van Meta aanvaarden (van `Meta-Llama-3-8B-Instruct`, niet alleen van 3.1) en een leestoken zetten in Edit, Editor Preferences, Plugins, Kimodo, onder Authentication, in het veld Hugging Face Token. Dat veld bestaat pas als de plugin aan staat en de editor herstart is. Het token wordt per gebruiker bewaard onder `Saved/`, buiten git. Geheugen volgens de plugin zelf: de tekstencoder in 4 bit kost ongeveer 6 GB en mag in het werkgeheugen staan; het bewegingsmodel draait op de GPU of, trager, op de CPU. De eerste keer laden vraagt kort bijna 15 GB werkgeheugen, en de laptop heeft er 16 | Getest op 16 dec 2026, spec en verslag in [`specs/kimodo-proef.md`](specs/kimodo-proef.md). Het draait op de laptop: model op de GPU (samen met de editor 3,7 van 4 GB), tekstencoder in 4 bit op de CPU. Het eerste gebruik is eenmalig zwaar (23 minuten downloaden, 12 minuten omzetten met een piek van bijna 25 GB en de andere programma's dicht); daarna laadt het in 27 seconden en kost een generatie 3 tot 100 seconden. Een wandeling exporteert met root motion. Een aanval maakt Kimodo ter plaatse en trager dan een game-animatie; `Tools/EditorScripts/kimodo_aanval.py` genereert, meet en voegt de uitval toe. Het meest geschikt voor reacties, vallen en de gang per robotniveau. Bekend probleem uit de preview van 5.9: een geëxporteerde animatie kan ter plaatse lopen in plaats van vooruit ([forum](https://forums.unrealengine.com/t/ue-5-9-preview-kimodo-animgenoffline-exported-animation-walks-in-place/2856312)), en onze aanvallen hebben root motion nodig. Er is een toolset voor agents (`AnimGenOfflineWorkflowToolset`), dus Claude kan het via Unreal MCP aansturen. Hoe je de beschrijving schrijft: [`referenties/kimodo-prompting.md`](referenties/kimodo-prompting.md) |
| MetaHuman Markerless Motion Capture | Zelf een beweging opnemen met één camera | Beta, gratis op Fab, Windows, één acteur, vaste camera | Niet getest. Retargeten naar Manny en root motion nakijken |
| [QuickMagic](https://www.quickmagic.ai/) | Een opname met meerdere personages omzetten, voor gepaarde counters en takedowns (fase 4 en 5) | Betaalde webdienst met credits; volgens overzichtssites vanaf ongeveer 10 dollar per maand, de prijs op de eigen site is niet nagekeken. Exporteert FBX voor Unreal | Later. Kopen vraagt Jonas' ja |
| [Cascadeur](https://cascadeur.com/plans) | Een gegenereerde of opgenomen animatie bijwerken: timing, balans, contact | Losse toepassing; versie 2026.3.2 staat op de desktop. Het gratis plan exporteert alleen `.casc`, heeft geen Live Link en mag niet commercieel gebruikt worden. Exporteren naar FBX, Live Link met Unreal en commercieel gebruik (tot 100.000 dollar omzet per jaar) vragen het Indie-plan: 19 dollar per maand, of 8 per maand bij jaarbetaling (gelezen op 23 dec 2026). De [LiveLink-plugin op Fab](https://www.fab.com/listings/0a9ede1f-a442-49b8-9e29-fddc6992c803) is gratis maar bestaat alleen voor UE 5.5 tot 5.8 | Nagekeken op 23 dec 2026, zie [`specs/animatieplugins-proef.md`](specs/animatieplugins-proef.md). Jonas wacht voorlopig met Cascadeur (23 dec 2026): geen betaald plan, en de plugin heeft nog geen 5.9-versie. Een animatie die als FBX uit een ander programma komt, leest 5.9 goed in op Manny (getest langs Blender). Een betaald plan nemen vraagt Jonas' ja |
| [NVIDIA MotionBricks](https://github.com/NVlabs/motionbricks) | Een overgang genereren tussen twee poses die we al hebben, bijvoorbeeld de draai van het einde van een aanval naar de start van de volgende onder een hoek | Python met TensorRT op een NVIDIA-kaart, buiten Unreal. Model op het SOMA-skelet (380 MB in FP16), code Apache 2.0, gewichten onder de NVIDIA Open Model Agreement (commercieel toegelaten). Geen Unreal-plugin vrijgegeven | Onderzocht en getest op de desktop op 17 dec 2026: snel (2,2 ms per generatie in FP16) en precies in de hoek, maar de voeten glijden bij een draai op de plek en de overgangen zijn traag. Niet voor de snelle draai bij een doelwissel; hooguit later voor rustig voetenwerk, met voet-IK. Zie [`referenties/motionbricks.md`](referenties/motionbricks.md) |

Licenties van Guided Animation, zoals de plugin ze zelf vermeldt: de code van Kimodo is Apache 2.0, de gewichten vallen onder de NVIDIA Open Model License, en de tekstencoder onder de Meta Llama 3 Community License. De omgezette encoder blijft een lokale cache in `Intermediate/` en komt nooit in de repo.

## Animaties en assets

Gratis:

| Bron | Wat | Fase |
|---|---|---|
| [Game Animation Sample (GASP)](https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine) | 500+ locomotion-animaties, Motion Matching, Chooser. Laatste update voor UE 5.8 ([blog, aug 2026](https://www.unrealengine.com/tech-blog/download-the-latest-game-animation-sample-project-now-updated-for-ue-5-8)). Groot: alleen importeren wat nodig is. Vaste eerste bron voor animaties (Jonas, 18 dec 2026); de launcher biedt het aan als UE 5.9-project, gedownload op de desktop. Ingelezen op 18 dec 2026: geen stoten of trappen, wel een systeem voor interacties tussen twee personages (Motion Matched Interactions: `PoseSearchInteractionAsset` per paar aanvaller/slachtoffer, gekozen met motion matching, met warp-notifies): takedowns vanuit stilstand, wandelen en rennen in vier richtingen, duwen en tackles met ragdoll, plus rechtstaan na een ragdoll en een look-at-voorbeeld (LookAtPOI). Kandidaat voor finishers en reacties. Sinds 18 dec 2026 komt de locomotion van de speler eruit (zie [spec](specs/gasp-motion-matching.md#resultaat-18-dec-2026)). | 3 en verder |
| [Paragon-personages en -animaties](https://dev.epicgames.com/documentation/unreal-engine/free-epic-games-content-for-unreal-engine) | Volledige movesets: melee, magie, pistolen. Er bestaan [naar Manny geretargete versies](https://forums.unrealengine.com/t/kingboars-paragon-animations-retargeted-to-manny/2656824). | 8–9 |
| Mixamo | Gratis vechtanimaties, retargeten met de IK Retargeter. Ze hebben geen root-bot: de retargeter van 5.9 maakt root motion uit het bekken (op Root Motion, met Rotate With Pelvis en Maintain Offset From Pelvis uit), of een Blender-script doet het. Getest op 23 dec 2026 met clips van de mannequin, zie [`specs/animatieplugins-proef.md`](specs/animatieplugins-proef.md#root-motion-zonder-de-plugin) | 2, voor snelle prototypes |
| [voxel vision, Free Animation Library](https://forums.unrealengine.com/t/voxel-vision-free-animation-library/2495655) | ~100 animaties, waaronder counters, roll en slide. Gebruikers melden root-motionfouten. | 2–5 |

Betaald, gericht op freeflow (prijzen nakijken op Fab of itch voor een aankoop):

| Pack | Inhoud | Fase |
|---|---|---|
| [XM3 Combat Animations Pack #01](https://forums.unrealengine.com/t/xm3-studios-combat-animations-pack-01/2675083) | 20 mocap-slagen en -trappen op Manny | 2 |
| [Counter Attack](https://fab.com/listings/e6cfcf72-1e0f-4865-b886-97fcd34036fd) | 36 counters met reacties | 4 |
| [Melee Combat Counters (Rapa Motion)](https://rapamotion.itch.io/meleecounters) | 57 mocap-counters, root motion, vanaf $29,99 | 4 |
| [Counter & Finisher Animations](https://www.fab.com/listings/0a5b4bd8-bef8-4dc9-8b4e-4b1aac8677a5) | 15 counters, 10 finishers, 5 worp-finishers | 4–5 |
| [Hand to Hand Finishers Vol. 1](https://www.fab.com/listings/7c627390-107a-438c-8e48-49d0a62a9e5b) | 12 gepaarde finishers (2020) | 5 |
| [Brutal Finishers, Hand and Knife](https://fab.com/listings/851c49a7-a1d5-4df2-9ca7-204569f0f4ea) | 60 gepaarde animaties | 5 |
| [Sword Takedown Pack](https://www.fab.com/listings/dc5571ef-9236-4dba-bb2e-3023f67fdd15) | 20 gepaarde takedowns met zwaard | 8 |
| [GunFu Pistol Attacks](https://fab.com/listings/298050d1-73ec-42e9-937c-cdfcfbd4f3f3) | Gun-fu en gepaarde pistoolaanvallen | 9 |

Robotpersonage (fase 7): [Modular Sci-Fi Robot Low-poly Stylized](https://www.fab.com/listings/de70708d-416a-4652-ba23-78b1b4d05128) zit op het UE5-Mannequin-skelet met 53+ animaties en is een goede kandidaat om wisselonderdelen te testen. [Sci-Fi Cyber Robot Character 05](https://www.fab.com/listings/2fcd6e87-a031-46ce-b245-6b74b99f8b93) heeft 36 modulaire onderdelen op het UE4-skelet (retargetbaar). Placeholder-onderdelen kunnen ook met Unreal Canvas (5.9, experimenteel; werkt met je eigen modelsleutels, dus de kosten zijn voor ons) of de Meshy-skill. Mutable kan de onderdelen later samenvoegen tot één mesh.

Wat Jonas al in zijn Fab-bibliotheek heeft, staat in de vaultnotitie Fab-assets.

## Engine-plugins (ingebouwd)

Nagekeken op 16 dec 2026 in het `.uproject`, in de log van de editor en live met `PluginToolset.ListEnabledPlugins`. "Geladen" betekent: de module laadt in de editor. Een plugin die alleen meekomt met een editor-plugin zit niet in een gebouwd spel; zet hem in het `.uproject` op het moment dat de game hem gebruikt.

| Plugin | Rol | Fase | In het `.uproject` | Geladen in de editor |
|---|---|---|---|---|
| Motion Warping | Warpen naar het doelwit | 1–5 | Ja | Ja |
| ModelContextProtocol + AllToolsets | Claude en de editor | nu | Ja, alleen editor | Ja, 132 toolsets |
| UAF met AnimGraph, AnimNode, Layering, Warping, Chooser, PoseSearch en StateTree | De UAF-proef en later de overstap | 2–7 | Ja | Ja |
| Mutable | Modulaire robotonderdelen samengevoegd tot één mesh, kandidaat (5.9: uit beta) | 7 | Ja, sinds 15 dec 2026. De proef moet nog gebeuren | Ja |
| DebugDraw, Doodle | Debugvormen, tekenen op de viewport | nu | Ja, alleen editor | Ja |
| AnimGenOffline + Kimodo | Guided Animation | 2–10 | Ja, alleen editor (in `main` sinds 16 dec 2026) | Ja |
| AnimGen (experimenteel) | Een netwerk dat tijdens het spelen elk frame de houding bepaalt, getraind op eigen animaties. Kandidaat voor de gang per robotniveau | 7 | Nee. Op 23 dec 2026 getest in een apart project: trainen werkt op 5.9, zie [`specs/animatieplugins-proef.md`](specs/animatieplugins-proef.md#animgen-de-plugin-in-de-engine) | Niet in dit project |
| Fab met de module FabToolset | Jonas' Fab-bibliotheek doorzoeken en packs installeren | nu | Nee, standaard aan in de engine | Ja. Jonas is sinds 16 dec 2026 aangemeld bij Fab; de aanmelding blijft bewaard |
| PerfToolset | Performance meten vanuit Claude | 6 | Nee, komt mee met AllToolsets | Ja, alleen editor |
| Pose Search (Motion Matching) | Locomotion van de speler (sinds 18 dec 2026), later per robotniveau | nu, 7 | Ja, sinds 18 dec 2026 | Ja |
| Animation Warping | Offset Root Bone, Foot Placement en Leg IK in `ABP_PlayerMotionMatching`, zoals GASP | nu | Ja, sinds 18 dec 2026 | Ja |
| Curve Expression (experimenteel) | RemapCurves: zet de contactcurves van de GASP-animaties om naar voetsnelheid voor Foot Placement, zoals GASP | nu | Ja, sinds 18 dec 2026 | Ja |
| Chooser | Contextuele keuze | 7 | Nee, komt mee met UAFChooser. De locomotion kiest haar database in C++ (`URRLocomotionSet::SelectState`) | Ja |
| RRPoseSearchTools (eigen, alleen editor) | Vult een Pose Search Database vanuit Python; de animatielijst is in UE 5.9 niet vanuit Python te schrijven | nu | Ja, in `Plugins/` | Ja |
| StateTree (met GameplayStateTree) of Behavior Tree + EQS | Vijand-AI, cirkelen rond de speler | 4 | Nee. StateTree komt mee met UAFStateTree en GameplayStateTree staat standaard aan. Behavior Tree zit in de engine. Sinds 5.9 heeft StateTree de voorkeur (zie hierboven) | Ja |
| Gameplay Abilities (GAS) | Abilities, cooldowns, upgrades | 7–8 | Nee. Geladen in de editor via AllToolsets, dus niet in een gebouwd spel: toevoegen zodra we GAS gebruiken | Ja, alleen editor |
| Common UI | Upgradescherm met controller | 6 | Nee. Zelfde verhaal als GAS: toevoegen in fase 6 | Ja, alleen editor |
| Contextual Animation | Gepaarde counters en takedowns | 4–5 | Nee, aanzetten in fase 4 | Nee |
| Unreal Canvas | Conceptart en placeholder-meshes | nu | Nee. Vraagt eigen modelsleutels, dus Jonas' ja | Nee |

## Documentatie per fase

| Fase | Documentatie |
|---|---|
| 2 Combo | [Motion Warping](https://dev.epicgames.com/documentation/unreal-engine/motion-warping-in-unreal-engine), [Automation Test Framework](https://dev.epicgames.com/documentation/unreal-engine/automation-test-framework-in-unreal-engine), [C++-tests schrijven](https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine), [Automation Spec](https://dev.epicgames.com/documentation/unreal-engine/automation-spec-in-unreal-engine) (BDD-stijl, past bij combo- en bufferregels), [Low-Level Tests](https://dev.epicgames.com/documentation/unreal-engine/low-level-tests-in-unreal-engine) (snelle tests voor pure logica) |
| 3 Doelselectie | [Pose Warping](https://dev.epicgames.com/documentation/unreal-engine/pose-warping-in-unreal-engine), [AnimationWarping API](https://dev.epicgames.com/documentation/unreal-engine/API/PluginIndex/AnimationWarping) |
| 4 Vijanden | [StateTree quick start](https://dev.epicgames.com/documentation/unreal-engine/statetree-quick-start-guide), [StateTree-overzicht](https://dev.epicgames.com/documentation/unreal-engine/overview-of-state-tree-in-unreal-engine), [Behavior Tree](https://dev.epicgames.com/documentation/unreal-engine/behavior-tree-in-unreal-engine---overview), [AI-overzicht](https://dev.epicgames.com/documentation/unreal-engine/artificial-intelligence-in-unreal-engine), [Contextual Animation API](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ContextualAnimation/UContextualAnimUtilities), [StateTree beginners guide (community)](https://forums.unrealengine.com/t/community-tutorial-a-statetree-beginners-guide/2726073) |
| 5 Freeflow compleet | Contextual Animation (zie fase 4) en de Arkham-analyses hieronder |
| 6 Roguelite-loop | [Action Roguelike](https://tomlooman.com/unreal-engine-sample-game-action-roguelike/), [GPU Lightmass](https://dev.epicgames.com/documentation/unreal-engine/gpu-lightmass-global-illumination-in-unreal-engine), [CPU Lightmass](https://dev.epicgames.com/documentation/unreal-engine/cpu-lightmass-global-illumination-in-unreal-engine), [Static light mobility](https://dev.epicgames.com/documentation/unreal-engine/static-light-mobility-in-unreal-engine) |
| 7 Robotprogressie | [Motion Matching](https://dev.epicgames.com/documentation/unreal-engine/motion-matching-in-unreal-engine), [Pose Search API](https://dev.epicgames.com/documentation/en-US/unreal-engine/API/Plugins/PoseSearch), [GASP](https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine) |
| 8 Uitbreiding | [Lyra](https://dev.epicgames.com/documentation/unreal-engine/lyra-sample-game-in-unreal-engine), [Abilities in Lyra](https://dev.epicgames.com/documentation/unreal-engine/abilities-in-lyra-in-unreal-engine), [GASDocumentation](https://deepwiki.com/tranek/GASDocumentation) |
| 9–10 | Paragon-animaties, gepaarde takedowns; Guided Animation (5.9, experimenteel) voor eigen baasanimaties |

Leesvoer over het ontwerp van freeflow: [Batman Arkham-combat analyse](https://gamedesignskills.com/game-design/batman-arkham-combat/), Game Developer [deel 1](https://gamedeveloper.com/design/batman-arkham-design-analysis-part-1-) en [deel 2](https://gamedeveloper.com/design/batman-arkham-design-analysis-part-2-), de GDC-talk [Punching Across the Room in Batman: Arkham Shadow](https://schedule.gdconf.com/session/punching-across-the-room-in-batman-arkham-shadow/914380), en de devlog [Making combat feel good](https://lghts.itch.io/iron-reclamation/devlog/1092177/making-combat-feel-good-fair-readable-and-responsive-ai) over een attack-token-pool, positionering rond de speler en gelaagde animatie.

## Wat het nakijken opleverde

- Klopt: UE 5.9 is uit en heeft een ingebouwde MCP-server en Unreal Assistant ([Epic](https://www.unrealengine.com/news/unreal-engine-5-9-is-now-available)). Epic's plugin is MIT, staat in de officiële marketplace en vraagt `ModelContextProtocol` en `AllToolsets` ([GitHub](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin)). GASP kreeg in augustus 2026 een update voor UE 5.8.
- Bijgesteld: de Epic-plugin installeer je voor het hele project via `enabledPlugins` in `.claude/settings.json`, niet met een losse installatie per machine. De plugin levert zelf geen `.mcp.json`; die van ons wijst al naar poort 8000.
- Rechtgezet na het lezen van de README: Action Roguelike heeft geen licentiebestand, maar Looman staat toe dat je de code en content gebruikt voor je eigen Unreal-game. Alleen de Paragon-assets vallen onder Epic's beperkingen. De eerste versie van dit overzicht zei "lezen, niet kopiëren" en was dus te streng.
- Bijgesteld: een Stop-hook die bij elke beurt bouwt en test, zou minuten duren en botsen met een open editor. De testpoort controleert daarom alleen of er getest is na de laatste C++-wijziging.
- Niet nagekeken: Fab-prijzen, sterrenaantallen en de nieuwe EULA-drempel ($10 miljoen voor seats, royalty blijft 5% boven $1 miljoen). Voor dit project verandert de EULA nu niets.
- UE 5.9 is vijf dagen oud. Veel packs en tools vermelden 5.6–5.8. Animaties werken meestal; code-plugins eerst testen.
