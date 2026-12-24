---
type: vault-update
project: Robot Roguelite
onderwerp: Personage LV 01, het Tripo-hoofd slaagt, de robotarm in ronde 3
datum: 2026-12-24
repo: soypro12/curly-octo-sniffle
branch: claude/project-thread-h7cawh
---

# Personage LV 01: het Tripo-hoofd slaagt, de robotarm in ronde 3

Te verwerken in de vault (map Game) door de eerstvolgende sessie op de laptop. Verwijder dit bestand daarna.

## Logboek

> [!note] 24 dec 2026, nacht
> - Het hoofd uit Tripo is door Opus bewerkt (`hoofd_tripo.py`): ware grootte, kleren en kabels weg, achterhoofd, neus en omtrek naar de twee kale portretten, eigen oogbollen. Twee nieuwe juryleden keurden het blind: twee keer "dezelfde man", twee keer een 8. Het is het eerste hoofd dat de regel haalt.
> - De MetaHuman-proef met het hoofd van ronde 4 is gelukt in een eigen project op de desktop. De grote vorm komt over, de oren worden te klein en de rimpels verdwijnen.
> - De robotarm is herbouwd naar versie 4 van het maatbestand en opnieuw blind gekeurd: 6,5 en 6 tegen 7,5 en 8 voor de karaktersheet. Vooruit tegenover ronde 1 (5 tegen 8), nog niet geslaagd.
> - Het lampje van de arm bleef bleek roze. Oorzaak: de kleurweergave AgX maakt fel oranje bleek. De lens gloeit nu zwakker en het glas is bijna zwart; zo leest het als amber.
> - Ronde 3 van de arm (dikkere buizen, drie soorten klemmen, een rugplaat op de hand, gesloten vingertoppen, een afwerking per metaalsoort) gaf in de blinde keuring 6 tegen 8: niet vooruit. De aanpak is omgegooid: eerst de omtrek van de sheet meten en met een grijs model halen, dan pas detail.
> - De tweede versie van het Tripo-hoofd slaagde opnieuw ("dezelfde man", 8 en 7), zonder hoger te scoren. Kaak en kin gingen vooruit; oogleden, lippen, neusgaten en oren worden in versie 3 per onderdeel geboetseerd.

## Beslissingen

- **Hoofd: A en C proberen, ronde 4 bewaren** (Jonas, 23 dec 22:51): "Laat ons A eens proberen maar hou zeker het hoofd bij dat je nu al gemaakt hebt. Probeer ook eens C". A is het Tripo-hoofd dat Opus aanpast, C het hoofd van ronde 4 door MetaHuman.
- **Open bij Jonas** (voorgelegd op 24 dec): welk hoofd verdergaat naar ogen, huid en gezichtsrig. Aanbevolen is A.

## Techniek

Voor de notitie `Techniek/Personage LV 01`:

- Een hoofd uit functies (rondes 1 tot 4) haalt de omtrek op de millimeter maar niet de vormen erbinnen: oogleden, mond, wallen, hals. Een gegenereerd hoofd dat daarna naar de portretten getrokken wordt, haalt beide.
- MetaHuman From Custom Mesh draait zonder venster via Python (`MetaHumanCharacterEditorSubsystem`). Het MetaHuman-hoofd heeft 24.049 punten: fijn detail moet via een normal of displacement map van ons eigen hoofd terugkomen. Dat is nog niet getest.
- Groene controles zeggen dat het model klopt met het maatbestand, niet dat het maatbestand klopt met de referentie. Voor de arm ligt er nu eerst een beeld van het geheel naast de sheet, voor het detail.
- De woorden van een jury volgen werkt niet als stuurmiddel. Ronde 1 vond het lampje te groot, ronde 3 vond het anderhalf tot twee keer te klein; ronde 2 vroeg een handrug als plaat, ronde 3 noemde die plaat een doos. Meet de referentie zelf en gebruik de jury alleen als toets.
- Blijven de cijfers twee rondes staan, dan verandert de aanpak en niet de lat. Bij de arm is dat van "onderdelen bijbouwen" naar "silhouet eerst", bij het hoofd van "de omtrek bijtrekken" naar "per onderdeel boetseren".
- Onder AgX verbleekt een felle, verzadigde kleur. Een gloeiend lampje hou je onder een sterkte van ongeveer 0,6; de gloed op de omgeving komt van een apart lichtje.

## Hub

- Status personage LV 01: taak 2 (hoofd) wacht op Jonas' keuze van het hoofd, met het Tripo-hoofd twee keer geslaagd in de blinde keuring en een derde versie in de maak; taak 4 (robotarm) is na drie rondes niet geslaagd (6 tegen 8) en wordt vanuit het silhouet van de sheet herbouwd.
- Nog geen PR: de branch `claude/project-thread-h7cawh` loopt door tot de arm de keuring haalt.
