---
type: vault-update
project: Robot Roguelite
bijgewerkt: 2026-12-23
---

# Vault-update: plan voor het fotorealistische level 1-personage

Te verwerken door de eerstvolgende sessie op de laptop. Verwijder dit bestand daarna.

## Logboek (nieuwe ingang bovenaan)

**23 dec 2026, plan level 1-personage.** Jonas vroeg een fotorealistisch model van Level 1 · A in twee versies (cutscene en spel), op het skelet van Manny, met een schort die beweegt en de sigaret als losse asset. Opus 5.6 modelleert, Fable regisseert en kijkt na. Het plan staat in `docs/specs/personage-lv01.md`. Jonas beantwoordde dezelfde dag de negen vragen (zie Beslissingen). Er is nog niets gebouwd: het modelleren wacht op zijn keuze van het skelet, waarvoor de voor- en nadelen van Manny in de spec staan. Vier nieuwe referentiebeelden (A-pose zonder schort) komen bij de start van het werk vanaf de desktop in `docs/referenties/game-references/Robotarm-L01/AssetHub-LV01-ZonderSchort/`.

## Hub Robot Roguelite (open punten)

- Level 1-personage: plan klaar, wacht op Jonas' keuze van het skelet (loopt deels vooruit op roadmapfase 7).

## Beslissingen (nieuwe ingangen bovenaan, 23 dec 2026)

- **Level 1 · A is het startpersonage.** Robotbeen B en Beide Benen zijn latere upgrades op dit model.
- **Kleding level 1**: de wijde broek met gereedschap van de sheet. Alleen het rokdeel van de schort kan af en beweegt als doek; borststuk en bretellen blijven.
- **Robothand level 1**: duim en drie werkende vingers, de pink een stomp.
- **Cutscenes worden vooraf gerenderd** (op de desktop). Hij praat in cutscenes; tijdens het spelen volstaat mimiek.
- **Modelleren**: Jonas wil vooral zien wat Opus 5.6 zelf kan. Tripo is een aanvulling, tot 3000 credits. De MetaHuman-plugin mag op de desktop.

## Voorstellen in het plan (nog geen beslissingen)

- Gewrichten exact op die van Manny, zodat de onzichtbare mannequin met retarget wegvalt. Jonas vroeg de voor- en nadelen; zijn keuze volgt.
- Opus maakt elk onderdeel zelf in Blender; het hoofd krijgt daarna via MetaHuman Creator (From Custom Mesh) de gezichtsrig voor spraak. Spelversie als afgeleide mesh zonder de MetaHuman-rig, vanwege de 4 GB van de laptop.
- Robotarm met code gemodelleerd, elk bewegend deel los.
- Rokdeel van de schort met zowel Chaos Cloth als botten; een proef beslist wat in het spel draait.
