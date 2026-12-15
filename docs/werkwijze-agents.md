# Werkwijze: Fable regisseert, Opus bouwt

Sinds 15 dec 2026 bouwen we features in rondes met vaste rollen. De hoofdsessie draait op Fable: zij schrijft de spec, deelt het werk uit en controleert het. Het bouwen zelf gebeurt door subagents op Opus, elk met een eigen, leeg contextvenster. Zo blijft het overzicht bij één sessie die niet volloopt met compilerlogs, en bekijkt een andere lezer het werk dan wie het schreef.

Het voorstel komt van Jonas. De velden in de agentbestanden zijn nagekeken tegen de [Claude Code-documentatie over subagents](https://code.claude.com/docs/en/sub-agents); wat we bijstelden staat [onderaan](#nagekeken-en-bijgesteld).

## Rollen

| Rol | Wie | Model | Doet | Doet niet |
|---|---|---|---|---|
| Regie en audit | De hoofdsessie | Fable 5.2, effort high | Spec, taken uitdelen, het werk naast de architectuur leggen, committen, docs en vault | Grote stukken code schrijven terwijl een builder dat kan |
| `ue-cpp-builder` | Subagent | Opus, effort high | C++ in `Source/`, tests eerst, volledige build, tests draaien | Assets, de editor, committen |
| `ue-blueprint-builder` | Subagent | Opus, effort high | Blueprints, widgets, input, Data Assets en montages in de open editor via `unreal-mcp`; scripts in `Tools/EditorScripts/` | C++, Live Coding, committen |
| `ue-qa-reviewer` | Subagent | Fable, effort high | De ronde naast de spec leggen, Unreal-valkuilen zoeken, de koppeling C++ en Blueprint nakijken, build en tests draaien | Iets wijzigen |

De agentbestanden staan in `.claude/agents/`. `ue-qa-reviewer` is de vroegere `ue-cpp-reviewer`, uitgebreid met de spec, null-pointers, de Blueprint-koppeling en de testrun.

De hoofdsessie kies je zelf op Fable in de modelkiezer of met `claude --model fable`. Draait ze toch op een ander model, dan blijven de builders op Opus en de reviewer op Fable, want dat staat in hun eigen bestand.

## Een ronde per feature

1. **Spec** (hoofdsessie). Kopieer [`specs/_sjabloon.md`](specs/_sjabloon.md) naar `docs/specs/<onderwerp>.md`. De tabel "Grens C++ en Blueprint" en de takenlijst zijn verplicht. Kijk eerst in de [Fab-catalogus](fab-catalogus.md) en de [UE 5.9-notes](referenties/ue-5-9-release-notes.md). Eén taak is één beurt van één builder.
2. **C++** (`ue-cpp-builder`). Eén taak. De builder schrijft eerst de test, bouwt volledig met `Tools/build-and-test.ps1` en geeft een kort rapport terug: bestanden, haken voor Blueprint, testuitslag, afwijkingen.
3. **Audit**. `ue-qa-reviewer` controleert de ronde en draait de tests zelf opnieuw. De hoofdsessie leest zijn rapport en de diff, en legt het werk naast de architectuur. Moet er iets anders, dan gaat dat terug naar dezelfde builder (met een vervolgbericht, zodat hij zijn context houdt) of lost de hoofdsessie het zelf op als het klein is.
4. **Blueprint-laag** (`ue-blueprint-builder`). Pas als de C++ gebouwd is en de editor ermee herstart is. Commit vooraf, zodat elke wijziging in de editor terug te draaien is.
5. **Audit en commit**. Opnieuw `ue-qa-reviewer`. Is het oordeel akkoord en zijn de tests groen, dan commit de hoofdsessie de werkende tussenstand. Pas daarna begint de volgende taak.
6. **Afronden**. PR, `docs/projectomschrijving.md` en de vault, zoals in `CLAUDE.md` staat.

Een taak aan een builder is een afgebakende opdracht: de spec, het taaknummer, wat klaar betekent en wat de builder moet weten over de toestand (branch, staat de editor open). De builder ziet het gesprek van de hoofdsessie niet.

## Drie vaste regels

### 1. De grens tussen C++ en Blueprints

De spec legt per feature vast wat waar komt. De vuistregel:

- **C++**: basisklassen, componenten, de haken voor Blueprint (`UFUNCTION`, `UPROPERTY`, delegates), spellogica en rekenwerk. Alles wat een test moet kunnen bewaken.
- **Blueprint en assets**: afstelling, meshes, animaties en montages koppelen, input, UI-opmaak en UI-animatie, en het doorverbinden van een C++-event naar een C++-functie.

Geen spellogica in een graph. Mist de Blueprint-builder een haak, dan bouwt hij die niet na maar meldt hij het, en voegt de C++-builder hem toe.

De hook `protect-assets.mjs` bewaakt de grens bij bestandsbewerkingen: `ue-blueprint-builder` kan niet in `Source/` schrijven en `ue-cpp-builder` niet in `Content/`. Het is een vangnet: een shellcommando gaat er langs.

Blueprints verwijzen op naam naar C++. Wie een `UCLASS`, `UFUNCTION` of `UPROPERTY` hernoemt of verwijdert, zoekt eerst met `grep -rla "<Naam>" Content` welke assets hem gebruiken en voegt een CoreRedirect toe in `Config/DefaultEngine.ini`.

### 2. Eén schrijver in de editor

De editor verwerkt wijzigingen op één thread. Twee agents die tegelijk assets aanpassen, of twee MCP-aanroepen tegelijk, geven kapotte assets.

- Alleen de hoofdsessie en `ue-blueprint-builder` hebben de tools van `unreal-mcp`. De C++-builder en de reviewer krijgen ze niet.
- Er loopt nooit meer dan één `ue-blueprint-builder`, en de hoofdsessie blijft van de editor af zolang hij bezig is.
- Eén MCP-aanroep tegelijk, en wachten op het resultaat.
- Opslaan voor en na elke reeks wijzigingen. Vooraf, zodat wat daarna verandert van de builder is. Achteraf, zodat niets alleen in het geheugen van de editor staat.
- Commit voor een lange MCP-sessie.

### 3. Een header wijzigen vraagt een volledige build

Na een wijziging aan een header, een `.Build.cs`, een `.Target.cs` of het `.uproject` (een nieuwe of gewijzigde `UCLASS`, `USTRUCT`, `UENUM`, `UPROPERTY` of `UFUNCTION`) gaat de editor dicht en draait `Tools/build-and-test.ps1`: een volledige build met Unreal Build Tool en de tests headless.

- `ue-cpp-builder` gebruikt nooit Live Coding. Elke wijziging van hem gaat door de volledige build.
- Live Coding mag in de hoofdsessie voor een snelle proef met een wijziging in de body van een `.cpp`. Ook dan telt pas de headless run.
- Een builder sluit de editor niet zelf, want er kan onopgeslagen werk in zitten. Hij meldt dat de editor open staat; de hoofdsessie slaat op en sluit hem.

Volgens [Epic's documentatie](https://dev.epicgames.com/documentation/unreal-engine/using-live-coding-to-recompile-unreal-engine-applications-at-runtime) kan Live Coding met Object Reinstancing ook wijzigingen aan `UCLASS` en `UFUNCTION` aan, maar pointers naar vervangen objecten moet je dan zelf opruimen en de editor kan bij het afsluiten crashen. In fase 1 liep onze editor één keer vast na een Live Coding-compile (zie `findings.md`). De testpoort leest bovendien het rapport van de headless run. Daarom is de volledige build de regel.

## Wanneer Fable zelf bouwt

- **Klein werk**: een paar regels, een hernoeming, een docfix. Delegeren kost dan meer dan het oplevert.
- **Als Opus vastloopt**: de C++-builder stopt na drie pogingen op dezelfde fout en meldt wat hij probeerde. De hoofdsessie lost het dan zelf op, of start `ue-cpp-builder` voor die ene taak met `model: fable`.
- **Zwaar reken- of enginewerk**: ingewikkelde vectorwiskunde, eigen shaders, diep in de broncode van de engine.
- **Specs, docs en de vault** schrijft de hoofdsessie altijd zelf.

## Wat er technisch achter zit

| Wat | Hoe |
|---|---|
| Model en effort per agent | `model` en `effort` in het agentbestand. Een subagent op een ander model dan de hoofdsessie krijgt haar effort niet mee; Opus 5.5 zou zonder het veld op `medium` draaien. |
| Tools per agent | `tools` in het agentbestand. De builders krijgen alleen wat ze nodig hebben, dus niet de vele andere MCP-servers van de sessie. `mcp__unreal-mcp__*` geeft de Blueprint-builder alle tools van de editor. |
| Epic's skill voor de editor | `skills` in het bestand van `ue-blueprint-builder` laadt `unreal-mcp` vooraf in zijn context. |
| Testpoort voor de C++-builder | De hook `SubagentStop` in `.claude/settings.json` draait `test-gate.mjs` voor `ue-cpp-builder`: is er C++ gewijzigd na de laatste groene testrun, dan mag hij niet afronden. De hoofdsessie heeft dezelfde poort als Stop-hook. |
| Hooks binnen een subagent | De hooks op tools uit `.claude/settings.json` (asset-guard, clang-format, testcheck) gelden ook voor wat een subagent doet. |
| Context | Een subagent start met zijn eigen prompt, `CLAUDE.md`, de git-status en zijn opdracht. Alleen zijn laatste bericht komt terug. |
| Nieuwe of gewijzigde agentbestanden | Worden bij de start van een sessie geladen. Een lopende sessie zag ze in de testronde pas na een tijd. Start na een wijziging dus een nieuwe sessie, of gebruik `/agents`. `claude plugin validate .claude/agents` controleert de frontmatter. |

## Nagekeken en bijgesteld

Het voorstel was plakwerk van elders, met links naar blogs en video's. Dit is wat het nakijken opleverde:

- **`model`, `tools`, `effort`, `skills`** bestaan en werken zoals het voorstel zegt. `model: opus` en `model: fable` zijn geldige aliassen.
- **`isolation: worktree` bestaat, maar staat niet in onze agentbestanden.** Een worktree vertrekt standaard van de standaardbranch op de remote en niet van de werkbranch (tenzij `worktree.baseRef` op `head` staat), en bevat alleen wat in git zit. Voor dit project betekent dat: geen `Binaries/` en `Intermediate/`, dus een volledige build per worktree, en geen editor die ernaar kijkt. We bouwen ook één deeltaak tegelijk, dus er is niets om te isoleren. Wie ooit twee stukken pure C++ tegelijk wil laten bouwen, geeft `isolation: worktree` mee bij die ene aanroep.
- **Eén reviewer in plaats van twee.** Het voorstel noemde een nieuwe `ue-qa-reviewer` naast wat er al was. Die is samengevoegd met `ue-cpp-reviewer`.
- **De reviewer draait op Fable.** Het voorstel liet de keuze tussen Fable en Opus. De reviewer is de kwaliteitspoort, en met een ander model dan de builder leest er een andere lezer mee.
- **Live Coding** faalt niet altijd bij headers, zoals het voorstel zegt. De regel blijft, om de redenen hierboven.
- **Wat de bestaande opzet al deed**: de testpoort, de asset-guard, de testcheck, `/ue-build-test` en Epic's plugin stonden er al. Ze zijn uitgebreid met de builders.
- **Niet overgenomen**: de links naar Medium, Reddit, YouTube en mcpmarket zijn niet als bron gebruikt, en er is niets van geïnstalleerd. Multiplayer en het Gameplay Ability System uit de inleiding van het voorstel spelen in dit project nog niet.
- **Niet afdwingbaar vanuit de repo**: op welk model de hoofdsessie draait. Dat kies je bij het starten.

## Getest

Op 15 dec 2026 liep één kleine, echte ronde: [`specs/levenspunten-verhouding.md`](specs/levenspunten-verhouding.md), een functie `GetHealthFraction()` op `URRHealthComponent`.

| Stap | Wie | Model (uit het transcript) | Uitkomst |
|---|---|---|---|
| Spec | Hoofdsessie | Fable 5.2 | Spec van het sjabloon, met de grens-tabel en twee taken |
| Taak 1, C++ | `ue-cpp-builder` | Opus 5.5 | Eerst de test tegen een stub (rood), dan de functie. Volledige build, 14 van 14 tests groen. Niets gecommit, niets buiten `Source/` |
| Review | `ue-qa-reviewer` | Fable 5.2 | "Akkoord na kleine punten". Draaide build en tests zelf opnieuw (14 van 14) en vond twee kleine punten: de extra controle van de builder had geen test, en de spec beschreef haar niet |
| Verwerken | Hoofdsessie | Fable 5.2 | Beide punten zelf verwerkt (klein werk), daarna build en tests: 14 van 14 groen, en commit |
| Taak 2, editor | `ue-blueprint-builder` | Opus 5.5 | Leesronde in de open editor via unreal-mcp: de haak bestaat, `BP_TrainingDummy` erft van `ARRTrainingDummy`, de verhouding is 1 bij 100 van 100 levenspunten, en de vijf Health-tests zijn groen in de editor. Geen asset gewijzigd, `git status --short Content` leeg |

Wat de ronde liet zien:

- De modellen kloppen met de agentbestanden, en Epic's skill `unreal-mcp` stond bij de start in de context van de Blueprint-builder.
- De MCP-tools van de editor staan niet meteen in de lijst van de Blueprint-builder; hij vindt ze met ToolSearch. Dat staat nu in zijn bestand, samen met hoe je de ouderklasse van een Blueprint leest.
- De reviewer vond iets wat de builder en de spec misten: `ClampMin` begrenst alleen het invoerveld in de editor, dus een default van nul is mogelijk.
- De asset-guard is met acht gesimuleerde aanroepen getest (elke builder aan de verkeerde kant wordt tegengehouden, de hoofdsessie niet).

Wat nog niet getest is:

- De Blueprint-builder heeft nog geen asset gemaakt of gewijzigd. Er lag geen Blueprint-werk klaar, dus zijn eerste echte bouwtaak komt in fase 2.
- De C++-builder liep in een losse sessie (`claude -p`), omdat de lopende sessie de nieuwe agentbestanden toen nog niet zag. De reviewer en de Blueprint-builder zijn wel vanuit de hoofdsessie gestart.
- Het terugsturen van reviewpunten naar dezelfde builder met een vervolgbericht, en een builder die vastloopt en teruggeeft aan de hoofdsessie.
- De testpoort op `SubagentStop` heeft in deze ronde niet hoeven ingrijpen: de builder testte uit zichzelf.
