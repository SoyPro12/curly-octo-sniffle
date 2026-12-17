---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: Fase 3, doelselectie met de stick
---

# Vault-update: fase 3, doelselectie met de stick (17 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand. Bron van waarheid: `docs/projectomschrijving.md` ("Wat er staat na fase 3") en `docs/specs/fase-3-doelselectie.md`.

## Robot Roguelite.md (hub)

- Roadmap: fase 3 (Doelselectie) staat op klaar, 17 dec 2026. Volgende fase: 4, de eerste vijand.
- Status in één zin: de stick kiest tussen vier trainingspoppen, en van ver opent het personage met een sprong die landt in een rechtse hoek.

## Roadmap (notitie of tabel)

| Fase | Status |
|---|---|
| 3 Doelselectie | Klaar (17 dec 2026), spec `docs/specs/fase-3-doelselectie.md` |

## Nieuwe notitie: Fase 3 - Doelselectie.md

Link vanuit de hub en vanuit de notities Combat en Animatie.

- **Stick kiest het doelwit.** Bij elke slag gaat het personage naar de pop in de richting van de stick (ten opzichte van de camera). Elke pop binnen 60 graden aan elke kant van de stick krijgt een score: hoek weegt 1, afstand 0,5. De beste wint. Zonder sturen kiest het de dichtste pop, zoals voorheen.
- **Niets in de richting van de stick**: het personage draait naar de stick en slaat in de lucht.
- **Zichtlijn**: een pop achter een muur is geen doelwit.
- **Midden in een combo wisselen** kan: de stick naar een andere pop, en de volgende slag gaat daarheen.
- **Aanvallen kunnen nu afhangen van afstand en hoek**, en een eigen eindafstand hebben. Een stap van de combo kan meer aanvallen hebben; de meest specifieke die past, speelt.
- **Afstellen**: `TargetConeHalfAngle`, `TargetAngleWeight` en `TargetDistanceWeight` op het combat-component van `BP_ThirdPersonCharacter`.
- **Vier poppen** in `Lvl_ThirdPerson`, op -40, -8, 25 en 55 graden van de kijkrichting van de start, op 260 tot 520 cm.
- **Tests**: 100 Automation Tests, alle groen (78 voor fase 3, 22 erbij). Op de echte assets gemeten: de openingsaanval raakt van 300, 450 en 600 cm op 0,717 s, de aanvaller staat dan hoogstens 1,5 cm van zijn eindplek en eindigt op 110 cm van de pop.
- **Bekende grenzen**: geen markering op het gekozen doelwit; het hoofd draait nog niet vooraf naar de volgende tegenstander (fase 4); de draai bij een misser is een harde draai.

## Open vragen (notitie "Openingsaanval van ver")

Beantwoord, zet de status op beantwoord en link naar de nieuwe notitie:

- **Hoe opent de speler een gevecht van ver?** Met een aparte openingsaanval, zoals Jonas voorstelde. `AM_Attack_Opener_01` speelt in stap 0 en stap 1 van de combo als het doelwit op 300 cm of verder staat: een sprong naar het doelwit die landt in een rechtse hoek. De vuist raakt op het moment van aankomen (0,72 s, op elke afstand van 300 tot 600 cm). Eindafstand 110 cm.
- **Waarom raakte de oude eerste slag niet zichtbaar?** Gemeten: in de slag van de template reikt de vuist het verst op 0,40 s, als het personage nog maar 32 van zijn 150 cm heeft afgelegd; daarna stapt het nog 118 cm door. Van ver was het lichaam dus nog onderweg toen de vuist al uitgestrekt was.
- **Hoe is de openingsaanval gemaakt?** Samengesteld uit twee animaties van de template (`MM_Dash` voor de sprong, `MM_Attack_01` voor de hoek) door `Tools/EditorScripts/opener_aanval.py`. Geen pack en geen Kimodo: de Fab-bibliotheek had geen passende superman punch of springende trap, en Kimodo wordt in een andere thread nog bestudeerd.

Nieuwe open vragen (voor Jonas, na het spelen):

- Voelt de openingsaanval goed, of komt er een springende trap, een animatie uit een pack of een van Kimodo in de plaats? De code hoeft daarvoor niet te veranderen: alleen de animatie en de getallen in `fase2_assets.py`.
- Krijgt het gekozen doelwit een markering? Hyper Outliner staat in de Fab-bibliotheek; toevoegen vraagt Jonas' ja.
- Krijgt de derde slag van ver ook de openingsaanval, of houdt ze altijd haar eigen trap?

## Animatie.md (aanvulling)

- Derde manier om aan een animatie te komen, naast packs en Kimodo: twee bestaande animaties samenstellen met een script (`opener_aanval.py`). Het script schuift de slag in de tijd, mengt boven- en onderlijf apart, houdt het onderlijf in de uitvalshouding en rekent de IK-botten opnieuw uit. Het resultaat is bruikbaar als plaatshouder; bij de landing glijdt de achterste voet ongeveer 27 cm.
- Jonas' combat-principes (17 dec 2026) en fase 3: "geen idle tussen aanvallen" geldt ook voor de openingsaanval (het combovenster opent 0,12 s na de treffer). "Het hoofd draait alvast naar de volgende tegenstander" is genoteerd voor fase 4.

## Techniek/Unreal-tooling (aanvulling)

- Editorscripts draaien zonder editorvenster: `UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<pad> -unattended -nullrhi -nosplash -nosound`. Dat werkt voor Anim Sequences, montages, Data Assets en actors in een level. Niet voor AnimGraphs (Unreal MCP) en niet voor line traces in de editorwereld.
- Volgorde van de assetscripts: `opener_aanval.py`, `fase2_assets.py`, `fase3_assets.py`. Elk is herhaalbaar en bewaart alleen wat verschilt.
- Les: laat een builder clang-format alleen op `.h` en `.cpp` in `Source/` draaien. "Alles uit `git diff`" verminkte twee Python-scripts.

## Beslissingen.md

- **17 dec 2026, door Claude, binnen de spec van fase 3** (Jonas kan ze terugdraaien): zonder sturen kiest de aanval de dichtste pop; niets in de kegel is een misser met een draai; de openingsaanval speelt vanaf 300 cm in stap 0 en 1; eindafstand van de openingsaanval 110 cm.

## Logboek.md (nieuwe ingang)

**17 dec 2026: fase 3 gebouwd op de desktop.** PR 15 en PR 16 stonden al gemerged. Spec geschreven, C++ in twee taken door een Opus-builder (doelselectie, hoek en eindafstand; daarna tests op de echte assets), review door Fable, assets zonder editorvenster gebakken. Build geslaagd, 100 van 100 Automation Tests groen, geen waarschuwingen.
