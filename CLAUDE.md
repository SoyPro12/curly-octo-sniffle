# Robot Roguelite (werktitel)

Third-person roguelite actiegame in Unreal Engine 5. De speler verslaat golven vijanden met freeflow combat (in de geest van de Arkham-games en de oude Assassin's Creed-games). Elke gewonnen arena opent een portaal naar het volgende level, en sterven hoort bij het spel.

Het hoofdpersonage is een half kapotte mens die met elke upgrade meer robot wordt: traag en gebroken op level 1, bijna volledig cyborg op level 10. Progressie is zichtbaar in uiterlijk en beweging, niet alleen in cijfers.

De volledige projectomschrijving staat in [`docs/projectomschrijving.md`](docs/projectomschrijving.md): concept, robotprogressie, klassen, freeflow combat, besturing, gameloop, technische aanpak, roadmap en open vragen. Lees ze bij de start van elke taak; ze is de bron van waarheid. Een schets van de geplande systemen staat in `docs/diagrammen/architectuur.html` (bron: `architectuur.json`, opnieuw te bouwen met archify).

Antwoord in het Nederlands.

## Basis-skills

Deze skills en tools liggen vast in `.claude/settings.json`, `.mcp.json` en `.claude/skills/`. Gebruik ze zo:

- **planning-with-files**: gebruik dit bij elke taak van meer dan een paar stappen (een nieuw combat-systeem, een upgrade-boom, een level-pipeline). Hou plan, bevindingen en voortgang bij in `task_plan.md`, `findings.md` en `progress.md`, niet alleen in de chat.
- **agent-skills**: volg deze skills bij het bouwen. Schrijf eerst een korte spec (bijvoorbeeld voor een combo-systeem of een vijandtype), werk test-driven waar het kan (C++-logica met Unreal Automation Tests of het Functional Testing-framework, gameplaylogica zoals schade, upgrades en wave-spawning eerst als testbare functies) en laat een code review lopen voor je iets als klaar meldt.
- **claude-mem / mem-search**: zoek bij de start van een taak in het geheugen naar eerdere beslissingen en werk over dat onderwerp (combat-tuning, upgrade-volgorde, animatiekeuzes). Doe geen werk opnieuw dat al gedaan is.
- **Playwright**: de game zelf draait niet in een browser, dus Playwright is er voor web-dingen rond het project: documentatie, een wiki of devlog-site, web-tools voor balancing of data. Test elke wijziging aan zo'n pagina in een echte browser en bekijk het resultaat voor je zegt dat het werkt. Voor de game zelf geldt hetzelfde principe: zeg pas dat iets werkt als het gebouwd is en in de editor of een build getest is.
- **Humanizer**: haal elke tekst voor mensen (README, documentatie, devlogs, commit- en PR-berichten, UI-teksten en in-game teksten) door Humanizer voor je hem oplevert.
- **obsidian-skills**: notities voor Jonas' Obsidian-vault schrijf je in Obsidian-flavored Markdown (wikilinks, callouts, properties). Gebruik Bases (bijvoorbeeld een overzicht van upgrades of vijanden) en Canvas (bijvoorbeeld de progressie van mens naar cyborg) waar dat past.
- **claude-obsidian**: gebruik dit wanneer onderzoek, artikels of beslissingen van dit project in de Obsidian-vault moeten landen, zoals referenties over freeflow combat, UE5-technieken of designbeslissingen. Maak gelinkte notities met bronnen en draai af en toe de health check (dode links, wezen). Schrijf nooit in mappen die gesynchroniseerd of overschreven worden.
- **archify**: maak een diagram bij de start van het project en bij een grote wijziging (plan of architectuur, bijvoorbeeld de opbouw van combat-, AI- en upgrade-systemen). Gebruik `archify-pr` bij het voorbereiden van een PR met een grote diff.
- **find-skills**: als een taak om een vaardigheid vraagt die het project nog niet heeft (bijvoorbeeld iets specifieks voor Unreal, Blueprints of animatie), zoek dan eerst met find-skills (skills.sh en `npx skills find`) naar een bestaande skill. Toon Jonas de beste opties met aantal installaties en GitHub-sterren, en installeer niets zonder zijn ja.
- **skill-creator**: als een werkwijze in dit project voor de tweede keer terugkomt (bijvoorbeeld een nieuw vijandtype of een nieuwe upgrade toevoegen), stel dan voor er een skill van te maken.
- **claude-code-setup**: de automation-recommender is één keer gedraaid bij de opzet. Draai hem opnieuw als het project sterk verandert, bijvoorbeeld zodra de UE5-projectbestanden en C++-code in de repo staan.

## Unreal-tooling

- **unreal-mcp** (`.mcp.json`): de officiële Unreal MCP-server in de editor (UE 5.8 en nieuwer) op `http://127.0.0.1:8000/mcp`. Werkt alleen lokaal met de editor open. Gebruik hem om actors, Blueprints, levels en assets te bekijken en te wijzigen in plaats van te gokken. Voor de game is dit wat Playwright voor web is: bekijk het resultaat voor je zegt dat het werkt.
- **Hooks** (`.claude/settings.json`): bewerkingen aan `.uasset`, `.umap` en de mappen `Binaries/`, `Intermediate/`, `Saved/` en `DerivedDataCache/` worden geblokkeerd. C++-bestanden worden na elke wijziging met clang-format en `.clang-format` geformatteerd.
- **/ue-build-test**: bouwt het project en draait de Automation Tests. Gebruik het voor je een C++- of gameplaywijziging als klaar meldt.
- **ue-cpp-reviewer** (subagent): laat hem elke C++-wijziging reviewen, naast de code review uit agent-skills.
- **Git LFS**: assets en media gaan via LFS (`.gitattributes`). Draai één keer `git lfs install` op elke machine.
