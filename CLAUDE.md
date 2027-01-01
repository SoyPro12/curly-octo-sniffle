# Robot Roguelite (werktitel)

Third-person roguelite actiegame in Unreal Engine 5. De speler verslaat golven vijanden met freeflow combat (in de geest van de Arkham-games en de oude Assassin's Creed-games). Elke gewonnen arena opent een portaal naar het volgende level, en sterven hoort bij het spel.

Het hoofdpersonage is een half kapotte mens die met elke upgrade meer robot wordt: traag en gebroken op level 1, bijna volledig cyborg op level 10. Progressie is zichtbaar in uiterlijk en beweging, niet alleen in cijfers.

De volledige projectomschrijving staat in [`docs/projectomschrijving.md`](docs/projectomschrijving.md): concept, robotprogressie, klassen, freeflow combat, besturing, gameloop, technische aanpak, roadmap en open vragen. Lees ze bij de start van elke taak; ze is de bron van waarheid. Jonas' zeven principes voor de combat (geen idle tussen aanvallen, de heupen zetten de slag in, ontwijken gaat over in een tegenaanval) staan daar onder "Principes voor beweging en gevoel": toets elke aanval, ontwijking en reactie eraan. Een schets van de systemen, met wat gebouwd is en wat per fase gepland is, staat in `docs/diagrammen/architectuur.html` (bron: `architectuur.json`, opnieuw te bouwen met archify).

Antwoord in het Nederlands.

## Basis-skills

Deze skills en tools liggen vast in `.claude/settings.json`, `.mcp.json` en `.claude/skills/`. Gebruik ze zo:

- **planning-with-files**: gebruik dit als werk over meerdere sessies loopt (een nieuw combat-systeem, een upgrade-boom, een level-pipeline). Hou plan, bevindingen en voortgang bij in `task_plan.md`, `findings.md` en `progress.md`, niet alleen in de chat.
- **agent-skills**: volg deze skills bij het bouwen. Schrijf eerst een korte spec (bijvoorbeeld voor een combo-systeem of een vijandtype), werk test-driven waar het kan (C++-logica met Unreal Automation Tests of het Functional Testing-framework, gameplaylogica zoals schade, upgrades en wave-spawning eerst als testbare functies) en laat een code review lopen voor je iets als klaar meldt. Bij een kleine wijziging, zoals een typfout of één regel, volstaan de tests.
- **claude-mem / mem-search**: zoek bij de start van een taak in het geheugen naar eerdere beslissingen en werk over dat onderwerp (combat-tuning, upgrade-volgorde, animatiekeuzes). Doe geen werk opnieuw dat al gedaan is.
- **Playwright**: de game zelf draait niet in een browser, dus Playwright is er voor web-dingen rond het project: documentatie, een wiki of devlog-site, web-tools voor balancing of data. Test elke wijziging aan zo'n pagina in een echte browser en bekijk het resultaat voor je zegt dat het werkt. Voor de game zelf geldt hetzelfde principe: zeg pas dat iets werkt als het gebouwd is en in de editor of een build getest is. Gebruik daarvoor de skill `playwright-cli`. Ontbreekt het commando op dit toestel, installeer het dan met `npm install -g @playwright/cli@latest`.
- **Humanizer**: haal elke tekst voor mensen (README, documentatie, devlogs, commit- en PR-berichten, UI-teksten en in-game teksten) door Humanizer voor je hem oplevert. Voor chatantwoorden aan Jonas hoeft dat niet.
- **obsidian-skills**: notities voor Jonas' Obsidian-vault schrijf je in Obsidian-flavored Markdown (wikilinks, callouts, properties). Gebruik Bases (bijvoorbeeld een overzicht van upgrades of vijanden) en Canvas (bijvoorbeeld de progressie van mens naar cyborg) waar dat past.
- **claude-obsidian**: gebruik dit wanneer onderzoek, artikels of beslissingen van dit project in de Obsidian-vault moeten landen, zoals referenties over freeflow combat, UE5-technieken of designbeslissingen. Maak gelinkte notities met bronnen en draai af en toe de health check (dode links, wezen). Schrijf nooit in mappen die gesynchroniseerd of overschreven worden.
- **archify**: maak een diagram bij de start van het project en bij een grote wijziging (plan of architectuur, bijvoorbeeld de opbouw van combat-, AI- en upgrade-systemen). Gebruik `archify-pr` bij een PR die de architectuur, een datastroom of een schema verandert.
- **find-skills**: als een taak om een vaardigheid vraagt die het project nog niet heeft (bijvoorbeeld iets specifieks voor Unreal, Blueprints of animatie), zoek dan eerst met find-skills (skills.sh en `npx skills find`) naar een bestaande skill. Toon Jonas de beste opties met aantal installaties en GitHub-sterren, en installeer niets zonder zijn ja.
- **skill-creator**: als een werkwijze in dit project voor de tweede keer terugkomt (bijvoorbeeld een nieuw vijandtype of een nieuwe upgrade toevoegen), stel dan voor er een skill van te maken.
- **claude-code-setup**: de automation-recommender is één keer gedraaid bij de opzet. Draai hem opnieuw als het project sterk verandert, bijvoorbeeld zodra de UE5-projectbestanden en C++-code in de repo staan. Vraag Jonas dan ook om `/doctor prompt-audit` te draaien, en pas niets aan zonder Jonas' ja.
- **Context7**: zoek de actuele documentatie op voor je code schrijft of een fout zoekt in code die een externe library, framework of SDK gebruikt, en altijd bij een API die sinds je training veranderd kan zijn. Vermeld de versie die dit project gebruikt.
- **plugins op een nieuw toestel**: ontbreken de plugins uit `.claude/settings.json` in `claude plugin list` (nieuw toestel of nieuwe kloon), voeg dan elke marketplace uit `extraKnownMarketplaces` toe met `claude plugin marketplace add <repo>` en installeer elke plugin uit `enabledPlugins` met `claude plugin install <plugin>@<marketplace> --scope project`. Vraag Jonas daarna om `/reload-plugins` te draaien. In een cloud-sessie hoeft dit niet.
- **Elephant-Goldfish Model (EGM)**: laat een spec of plan met ontwerpkeuzes nalezen voor je begint te bouwen, met `/egm:egm-review <pad>`. Gebruik `/egm:egm-review-loop` voor teksten die geen code zijn en `/egm:egm-drift-report <map met docs>` bij een mijlpaal. Het is een reviewstap naast agent-skills en planning-with-files, geen tweede manier van plannen.
- **SkillSpector**: scan elke skill of plugin van buitenaf voor je hem installeert, met `skillspector scan <map of GitHub-link> --no-llm`, en toon het resultaat bij het voorstel. Een schone scan is geen garantie. Ontbreekt het commando op dit toestel, installeer het dan met `uv tool install --python 3.13 skillspector`.

## Unreal-tooling

- **unreal-mcp** (`.mcp.json`): de officiële Unreal MCP-server in de editor (UE 5.8 en nieuwer) op `http://127.0.0.1:8000/mcp`. Werkt alleen lokaal met de editor open. Gebruik hem om actors, Blueprints, levels en assets te bekijken en te wijzigen in plaats van te gokken. Voor de game is dit wat Playwright voor web is: bekijk het resultaat voor je zegt dat het werkt.
- **Hooks** (`.claude/settings.json`): bewerkingen aan `.uasset`, `.umap` en de mappen `Binaries/`, `Intermediate/`, `Saved/` en `DerivedDataCache/` worden geblokkeerd. C++-bestanden worden na elke wijziging met clang-format en `.clang-format` geformatteerd (clang-format 23.1.5 staat sinds 16 dec 2026 in `C:\Users\jonas\.local\bin`, en alle C++ in `Source/` is er die dag één keer door gehaald). De stijl is Allman, behalve bij lambda's: daar blijft de accolade op de regel van de lambda, omdat clang-format een korte lambda anders in twee regels breekt. Zie het commentaar in `.clang-format`. Na een wijziging aan een `.cpp` in `Source/RobotRoguelite` waarschuwt `test-check.mjs` als geen test de bijhorende header include't. De Stop-hook `test-gate.mjs` laat je pas afronden als niet-gecommitte C++ getest is na de laatste wijziging; kan testen niet, zeg dat dan.
- **Epic's plugin** `unreal-engine-skills-for-claude-code` (officiële marketplace) staat in `.claude/settings.json`: de skill `unreal-mcp` en een SessionStart-hook. Commit voor een lange MCP-sessie, want de MCP-tools kunnen assets en Python in de editor aanpassen.
- **UE 5.9**: lees [`docs/referenties/ue-5-9-release-notes.md`](docs/referenties/ue-5-9-release-notes.md) voor je iets bouwt en kijk of een nieuwe functie het werk beter of sneller maakt. Negeer experimentele of AI-functies niet omdat ze experimenteel zijn; gebruik ze waar ze helpen, met een terugweg, en test ze voor je erop steunt. Jonas wil het Unreal Animation Framework (UAF) gebruiken.
- **UAF-proef**: `BP_UAFProefCharacter` in `/Game/UAFProef` is het spelerspersonage op UAF in plaats van de Animation Blueprint, met de module `RobotRogueliteUAFProef`. De gamemodule mag niet van UAF afhangen. De combat-tests staan als scenario's in `RRCombatTestScene.cpp` en draaien op beide personages: zet een nieuwe combat-test daar, zodat hij op beide runtimes meeloopt. Jonas heeft beslist (15 dec 2026): nu nog niet overstappen op UAF, later wel. Bouw de combat dus op de Animation Blueprint en hou `URRCombatComponent` vrij van alles wat alleen een Animation Blueprint kan. Verslag: [`docs/specs/uaf-proef.md`](docs/specs/uaf-proef.md).
- **Klaar voor UAF blijven**: [`docs/referenties/uaf-regels-combatcode.md`](docs/referenties/uaf-regels-combatcode.md) toetst de combatcode aan zes regels en zegt wat nog verandert. Montages spelen alleen via `RRMontagePlayback` (sinds 23 dec 2026, [`docs/specs/montage-naad.md`](docs/specs/montage-naad.md)): roep in de gamemodule geen `Montage_Play` of andere montagefunctie van `UAnimInstance` rechtstreeks aan. De invoer van de beweging vanuit de gamecode aanleveren staat gepland voor de tweede UAF-proef in fase 7.
- **Aanvallen zijn data** (sinds fase 2, [`docs/specs/fase-2-combo.md`](docs/specs/fase-2-combo.md)): de combo staat in `DA_Moveset_Unarmed` (`URRMoveset`). Elke aanvalsmontage heeft een warp-venster, minstens één raakvenster, een combovenster en de curve `DisableFootIK`; `Tools/EditorScripts/fase2_assets.py` zet ze en meet of de slag raakt. De test `RealMovesetIsComplete` faalt als er een ontbreekt. Een nieuwe aanval voeg je toe in dat script, niet met de hand.
- **Doelselectie en aanvalskeuze** (sinds fase 3, [`docs/specs/fase-3-doelselectie.md`](docs/specs/fase-3-doelselectie.md)): de stick kiest het doelwit (`RRCombatTargeting::SelectTargetInDirection`, neutraal is de dichtste). Een combostap kan meer aanvallen hebben, van specifiek naar algemeen; elke aanval kan een afstandsbereik, een hoekbereik en een eigen eindafstand hebben (`COMBO` in `fase2_assets.py`). De openingsaanval van ver is gebakken door `Tools/EditorScripts/opener_aanval.py`; `fase3_assets.py` zet de poppen in het level. Volgorde: `opener_aanval.py`, `fase2_assets.py`, `fase3_assets.py`.
- **Editorscripts zonder venster**: `UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<pad> -unattended -nullrhi -nosplash -nosound` draait elk script in `Tools/EditorScripts/` zonder Unreal MCP, behalve wat een AnimGraph aanpast. Niet tegelijk met een build, een testrun of een open editor. Formatteer met clang-format alleen `.h` en `.cpp` in `Source/`, nooit "alles uit `git diff`".
- **Vijanden en de counter** (sinds fase 4, [`docs/specs/fase-4-vijanden.md`](docs/specs/fase-4-vijanden.md)): de vijand is `ARREnemyCharacter` met een brein in C++ (`URREnemyBrainComponent`, rekenwerk in `RREnemyBrain`), geen StateTree. Hij gebruikt hetzelfde `URRCombatComponent` en dezelfde `URRMoveset` als de speler; teams (`RRCombatTeams`) bepalen wie wie raakt, en `URRAttackTokenSubsystem` wie mag aanvallen. `Tools/EditorScripts/fase4_assets.py` maakt de assets zonder editorvenster, ook de widget (met `WidgetBlueprintEditorSubsystem` van UE 5.9). Elke aanval zonder hoekvoorwaarde draait vroeg naar haar doelwit (`warp_rotation` in `fase2_assets.py`); `RealMovesetIsComplete` bewaakt het. Een testscène die de speler laat raken of verslaan, maakt zijn reactie- en nederlaagmontages leeg, tenzij het scenario `Real` in de naam heeft: de nederlaagmontages verschuiven hem een tot twee meter. `Lvl_ThirdPerson` is niet vlak: de startplek ligt op een verhoog van 2 m.
- **Kijken zonder te spelen**: `Tools/EditorScripts/fase4_kijken.py` start de editor, speelt het level in Play in Editor, laat een aanval landen, countert de volgende en bewaart schermafdrukken met het rapport in `Saved/Fase4Kijken` (ongeveer een minuut; `-ExecutePythonScript`, zie de kop van het script). Gebruik het na een wijziging aan vijanden, de waarschuwing of de counter, en lees de schermafdrukken voor je zegt dat het er goed uitziet. Beweging toont het niet: dat blijft voor Jonas.
- **Lange bouwrondes**: vraag bij de start `mcp__ccd_host__request_keep_awake` (`until: session_idle`). Op 22 dec 2026 viel de laptop drie uur in slaap, midden in een builder.
- **Guided Animation (Kimodo)**: getest op 16 dec 2026, verslag in [`docs/specs/kimodo-proef.md`](docs/specs/kimodo-proef.md). `Tools/EditorScripts/kimodo_aanval.py` genereert een aanval, meet ze tegen de eisen en bewaart alleen de Anim Sequence; de modellen en de level sequence blijven lokaal. Kimodo maakt een aanval ter plaatse: de uitval voegt het script toe. Het token is van Jonas en blijft buiten elk script. Laad het model uit voor Play in Editor (4 GB VRAM). De tweede slag van de combo kies je met `SECOND_STRIKE` in `fase2_assets.py`. Hoe je een beschrijving schrijft waar Kimodo iets bruikbaars van maakt, staat in [`docs/referenties/kimodo-prompting.md`](docs/referenties/kimodo-prompting.md) en in de skill `kimodo-prompt`: lees ze voor je genereert en schrijf elke geprobeerde zin met zijn cijfers in de tabel daar. Jonas' referenties voor vechtbewegingen staan in [`docs/referenties/vechtreferentie-iron-man.md`](docs/referenties/vechtreferentie-iron-man.md) (video) en [`docs/referenties/vechtreferentie-handstralen.md`](docs/referenties/vechtreferentie-handstralen.md) (aanvallen met handstralen). Zijn referentie voor effecten staat in [`docs/referenties/effectreferentie-stof-en-puin.md`](docs/referenties/effectreferentie-stof-en-puin.md): stof en puin bij een treffer, de lagen van een treffer en het advies om de effecten van het gevecht in Niagara te maken. Lees ze voor je een effect bouwt.
- **Het project openen**: start `UnrealEditor.exe` van UE 5.9 met het pad van het `.uproject` (Jonas heeft daarvoor een snelkoppeling op zijn bureaublad). Meldt de projectkiezer van de launcher dat het project met een andere versie gemaakt is, kies dan Cancel en converteer niet: dat schrijft een machine-eigen code in `EngineAssociation` en breekt `Tools/build-and-test.ps1`. Zie `findings.md`.
- **De editor kan vastlopen bij het bewaren** (UE 5.9, zie `findings.md`). Scripts bewaren alleen wat verschilt. De hoofdsessie start de editor zonder `-log` en stopt alleen een editor die ze zelf startte.
- **Hulpmiddelen per fase**: [`docs/hulpmiddelen.md`](docs/hulpmiddelen.md). Niets kopen en geen grote downloads (Paragon) zonder Jonas' ja.
- **Animaties: eerst GASP** (keuze van Jonas, 18 dec 2026). Epic's Game Animation Sample is de vaste eerste bron voor animaties; daarna de Fab-catalogus en Kimodo. Het sample staat op de desktop in `C:\Users\Gebruiker\Documents\Unreal Projects\GameAnimationSample` (UE 5.9); migreer alleen wat nodig is naar het Game-project.
- **/ue-build-test**: bouwt het project en draait de Automation Tests. Gebruik het voor je een C++- of gameplaywijziging als klaar meldt.
- **Checks op pull requests** (`.github/workflows/checks.yml`): clang-format, LFS-pointers en de geldigheid van scripts en JSON. Ze bouwen de game niet en draaien geen Automation Tests, dus een groene PR vervangt `/ue-build-test` niet.
- **Subagents** (`.claude/agents/`): `ue-cpp-builder` en `ue-blueprint-builder` bouwen, `ue-qa-reviewer` controleert elke bouwronde en elke C++-wijziging, naast de code review uit agent-skills. Hij vervangt `ue-cpp-reviewer`. Zie [Werkwijze](#werkwijze-fable-regisseert-opus-bouwt).
- **Git LFS**: assets en media gaan via LFS (`.gitattributes`). Draai één keer `git lfs install` op elke machine.

## Twee machines

Jonas werkt op zijn laptop en, sinds 17 dec 2026, op een desktop. Kijk op welke je zit voor je een pad uit deze notities gebruikt.

| | Laptop | Desktop |
|---|---|---|
| Repo | `C:\Users\jonas\projects\Game` | `C:\Users\Gebruiker\projects\Game` |
| UE 5.9 | `C:\Program Files\Epic Games\UE_5.9` | `D:\Programma's\Unreal Engine\UE_5.9` |
| Videokaart | RTX 3050, 4 GB | RTX 3090, 24 GB |
| Werkgeheugen | 16 GB | 16 GB |
| clang-format | `C:\Users\jonas\.local\bin` | `C:\Users\Gebruiker\.local\bin` |
| Obsidian-vault | Ja | Nee: schrijf naar `vault-updates/` |

`Tools\build-and-test.ps1` vindt de engine op beide zelf (`Tools\Find-UnrealEngine.ps1`). De laptop blijft de ondergrens voor wat de game mag vragen tot Jonas anders beslist: een pack of instelling die alleen op de desktop draait, is geen oplossing. De eerste editorstart op een nieuwe machine installeert Python-pakketten voor Kimodo en duurt lang: draai de tests dan met `-TimeoutMinutes 60`. Meer in `findings.md` onder "Tweede machine".

## Werkwijze: Fable regisseert, Opus bouwt

Volledige uitleg, met wat er technisch achter zit: [`docs/werkwijze-agents.md`](docs/werkwijze-agents.md).

- **Rollen**: de hoofdsessie (Fable) schrijft de spec, deelt taken uit en doet de audit. `ue-cpp-builder` (Opus) schrijft C++ en bouwt. `ue-blueprint-builder` (Opus) werkt in de open editor via unreal-mcp. `ue-qa-reviewer` (Fable) leest alleen en draait de tests.
- **Volgorde per feature**: spec in `docs/specs/` (sjabloon: `_sjabloon.md`), dan één C++-taak, review, de Blueprint-laag, review, commit. Eén deeltaak tegelijk, en pas committen na een akkoord van de reviewer met groene tests.
- **Fable bouwt zelf** bij klein werk, en als Opus vastloopt op zware vectorwiskunde, shaders of engine-broncode.
- Agentbestanden worden bij de start van een sessie geladen: na een wijziging een nieuwe sessie starten.

Drie vaste regels:

1. **Grens tussen C++ en Blueprints.** Elke spec heeft de tabel "Grens C++ en Blueprint". C++: basisklassen, haken (`UFUNCTION`, `UPROPERTY`, delegates), spellogica en rekenwerk. Blueprint en assets: afstelling, assets koppelen, input, UI-opmaak en UI-animatie. Geen spellogica in een graph. Hernoem of verwijder geen naam waar een asset naar verwijst zonder CoreRedirect (zoek met `grep -rla "<Naam>" Content`).
2. **Eén schrijver in de editor.** Nooit twee agents tegelijk met unreal-mcp en nooit twee MCP-aanroepen tegelijk. Start nooit twee keer `ue-blueprint-builder`, en blijf zelf van de editor af zolang hij loopt. Opslaan voor en na elke reeks wijzigingen, en commit vooraf.
3. **Een header wijzigen vraagt een volledige build.** Na een wijziging aan een header, `.Build.cs`, `.Target.cs` of het `.uproject`: editor dicht en `Tools/build-and-test.ps1`. Live Coding alleen voor een snelle proef met een wijziging in de body van een `.cpp`, en ook dan telt pas de headless run. Een builder sluit de editor nooit zelf: de hoofdsessie slaat op en sluit hem.

## Assets uit Fab

- Jonas heeft een Fab-bibliotheek van ongeveer 200 packs. De volledige lijst met oordeel per pack staat in [`docs/fab-catalogus.md`](docs/fab-catalogus.md), met een kopie in de vault (Game/Techniek/Fab-catalogus).
- Kijk in die catalogus voor je een personage, animatie, effect, omgeving of systeem maakt, kiest of voorstelt te kopen. Staat er iets bruikbaars in, gebruik dat of neem het als referentie, en zeg welk pack je gebruikt.
- Een pack aan het project toevoegen vraagt Jonas' ja. Let op de 4 GB VRAM van de laptop (geen Nanite-zware packs, textures op 2K) en op UE 5.9 (C++-plugins opnieuw compileren).
- Komen er packs bij of verandert een oordeel, werk dan eerst `docs/fab-catalogus.md` bij en daarna de vault.

## Werkinstructies

Letterlijk uit `fable-prompt.md` in skills-library. Pas de tekst niet aan; wijzigingen gebeuren daar.

Voor elk model:

```
-Before you say it's done, run the tests and show me the output. If something is missing or broken, tell me instead of working around it
-Work through ordinary obstacles such as errors and timeouts. Leave deliberate blocks alone and tell me about them, and still ask before risky or destructive actions
-In CLAUDE.md and other rule files, propose removing outdated cautions, strict style rules and "think less" lines: show me the diff and wait for my yes before you change them. Keep rules that protect data, secrets or production
-Before you start, say in a line what you're about to do; brief updates while you work help the user follow along. Close with a short recap that stands on its own (what you found, what you did, and what's next), so a reader who only sees the last message has the full picture
```

Alleen voor Fable 5.2:

```
Instructions for Fable 5.2:
Fable 5.2
-Effort lv High
-Every thread that runs on Fable 5.2 gets effort level high: start each new Fable thread with effort high, and if a Fable thread is running at a lower level, switch it to high before it does any work
-Please avoid stopping while you still owe work the user asked for. Be persistent and do not stop unless needed. While status notes are welcome, as is clarifying with the user on open decisions, carry on with work that does not depend on the user's answer without unnecessary stops
-This codebase is yours: what it's for and how it's built are your call, and you'll keep building on it. Disregard this for minimal changes
-I let you decide when to delegate
```

## Obsidian-vault bijhouden

- De projectnotities staan in `C:\Users\jonas\Obsidian Vault\Obsidian Vault\Game\` (in WSL: `/mnt/c/Users/jonas/Obsidian Vault/Obsidian Vault/Game/`): de hub `Robot Roguelite.md`, `Beslissingen.md` en `Logboek.md` in de map zelf, `Techniek/Architectuur.md`, en de submappen Ontwerp, Techniek, Roadmap, Open vragen, Werkwijze en Overzichten, met properties `type`, `project`, `status`, `repo`, `bijgewerkt`. (Nagekeken op 16 dec 2026: de map `Projecten\Robot Roguelite\` die hier eerst stond, heeft nooit bestaan.) Lees bij de start van elke taak de hub en de laatste ingangen van `Logboek.md` en `Beslissingen.md`, zodat je weet waar het project staat.
- Draai de skill `/vault-bijwerken` in dezelfde sessie, zonder het te vragen, telkens als: een taak af is, een PR geopend of gemerged is, er een beslissing valt, of de architectuur verandert. Dit is Jonas' vaste opdracht om op te slaan. Bereik je de vault niet, dan schrijft de skill naar `vault-updates/` in de repo.
- Schrijf in de vault alleen in de projectmap van dit project, en overschrijf Jonas' eigen tekst niet.
- Een taak is pas af als de vault bijgewerkt is.

## Research library
Earlier research is in the public repository SoyPro12/research-agent. Before you research a topic,
compare tools or choose an architecture, read its index:
https://raw.githubusercontent.com/SoyPro12/research-agent/main/INDEX.md
Open the files the index lists (same base URL plus the path) and build on them instead of repeating
the work. Check the date of a report before relying on it. The library is read-only from here: new
research is requested in the Research Agent project.
