---
type: vault-update
project: Robot Roguelite
status: te verwerken
repo: soypro12/curly-octo-sniffle
bijgewerkt: 2026-12-23
---

# Level 1-personage: ruw model op Manny's skelet (poort 1)

Te verwerken in de vault, map `Game`. Bron: `docs/specs/personage-lv01.md`, deel "Stand".

## Logboek (nieuwe ingang, 23 dec 2026)

- Taak 1 van het level 1-personage is klaar. Opus 5.6 bouwde het ruwe model in Blender als script (`Tools/Blender/lv01/blockout.py`), eerst op de gewrichten uit de tekening en daarna op Manny's gewrichten. Fable mat beide rondes na.
- Overlap met de A-pose-beelden op Manny's gewrichten: romp en benen 0,906 van voren en 0,905 van achter, 0,872 rechts en 0,883 links. Op de gewrichten uit de tekening was dat 0,936, 0,938, 0,915 en 0,924.
- De negen delen van de robotarm draaien exact om Manny's botten. Het model is 180,4 cm hoog en telt 59.909 vlakken.
- Poort 1 is gehaald: Jonas zag drie beelden en koos om Manny's schouders te houden.
- Opus is begonnen aan het hoofd in hoge resolutie (taak 2), omdat dat niet van die keuze afhangt.

## Beslissingen

- Jonas, 23 dec 2026, bij poort 1: Manny's schouders blijven (weg A). Ze zijn 3,3 cm per kant breder en 3,4 cm lager dan in de tekening, en de romp blijft smal. Reden: een skelet dat exact Manny is, speelt elke animatie zonder omzetting. De schouders versmallen is van tafel. Zet dit in [[Beslissingen]].
- Vastgesteld uit de beelden: de bretels lopen op de rug evenwijdig.

## Techniek (aanvullen in de notitie over het personage of in [[Architectuur]])

- Manny tegenover de tekening, op dezelfde schaal: schoudergewrichten 38,0 cm uit elkaar tegen 31,4 cm, en 3,4 cm lager. Heup en knie kloppen op een halve centimeter. De enkel ligt lager dan in de tekening door de laars.
- De romp houdt de maat van de tekening; alleen de schouderkop volgt Manny's gewricht. Wervelbotten hoeven alleen binnen de romp te liggen.
- Meetmethode: orthografische render op het vlak van het referentiebeeld, maskers vergelijken (`silhouet.py`), panelen met skelet (`toon.py`). Het referentiebord staat op 183 cm van haarpunt tot zool.
- Beelden van de desktop haal je op met de bestandstools van de thread. Schermafdrukken van het Blender-venster tonen een oud beeld.

## Hub

- Status van het personage: taak 0 en 1 klaar, poort 1 gehaald, taak 2 (hoofd) loopt.
- Open punten: extra botten bij de import, de import met `use_t0_as_ref_pose`, de knie die niet centraal in de broekspijp ligt.
