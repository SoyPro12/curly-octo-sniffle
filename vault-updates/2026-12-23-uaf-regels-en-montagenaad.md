---
type: vault-update
project: Robot Roguelite
datum: 2026-12-23
onderwerp: De combatcode naast de zes UAF-regels, en de montagehelper
---

# Vault-update: UAF-regels en de montagehelper (23 dec 2026)

Geschreven vanuit de cloud terwijl de laptop offline was. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand. Bronnen: `docs/referenties/uaf-regels-combatcode.md`, `docs/specs/montage-naad.md` en `docs/projectomschrijving.md` (Voorbereiding op UAF, Combatlogica, roadmap fase 5 en 7).

## Beslissingen.md (bovenaan)

- **23 dec 2026, door Jonas**: van de drie aanpassingen uit het rapport over de zes UAF-regels komen er twee nu, voor fase 5: montages spelen via één helper (`RRMontagePlayback`), en de test `RealTurnAttackPerSector` draait ook op het UAF-personage. De derde, de invoer van de beweging aanleveren vanuit de gamecode, wacht tot de tweede UAF-proef in fase 7.

## Logboek.md (bovenaan)

- **23 dec 2026**: Jonas' rapport "RobotRoguelite combat code against the six UAF rules" vastgelegd in de repo en nagekeken tegen `main` (`83619ec`). De code volgt vijf van de zes regels. De cijfers van het rapport kloppen; vijf punten kregen een correctie of nuance (onder meer: de 0,6 s van de vijand is zijn aankondiging en niet de wachttijd tussen aanvallen). De montagehelper en de UAF-test zijn dezelfde dag geschreven, en op de desktop gebouwd en getest: de build slaagde zonder compileerfout, `RealTurnAttackPerSector` is groen op het UAF-personage met dezelfde cijfers als op de Animation Blueprint, en de hele suite staat op 251 groen (was 246). De reviewer gaf akkoord na kleine punten, alle in de nieuwe tests. Details in `docs/specs/montage-naad.md` onder Resultaat.

## Techniek/UAF-proef (aanvulling)

- Nieuwe referentie: `docs/referenties/uaf-regels-combatcode.md`. Scorekaart: regel 1 (invoer aanleveren vanuit C++) deels, regels 2 tot 6 passen.
- Het gat bij regel 1 zit in de beweging: `URRLocomotionAnimInstance` haalt zijn invoer zelf op (`TryGetPawnOwner`, `IsSlotActive`). Op UAF moet de gamecode die aanleveren.
- Blijft liggen tot de proef in fase 7: vijanden op `ABP_Unarmed`, het traject van de Pose History, het level 1-personage via `ABP_LV01_Volger`, en de moveset van de vijand met één montage.

## Techniek/Combatlogica en Techniek/Architectuur (aanvulling)

- Het combat-component en de trainingspop spreken de animatie-instantie niet meer zelf aan. `RRMontagePlayback` (`Source/RobotRoguelite/Combat/`) speelt en stopt montages, meldt wanneer ze uitfaden en geeft elke afspeelbeurt een nummer waaraan een notify-venster haar slag herkent. Regel voor nieuwe code: geen `Montage_Play` of andere montagefunctie van `UAnimInstance` rechtstreeks in de gamemodule.

## Roadmap

- **Fase 05 - Freeflow compleet**: voorbereid op 23 dec 2026 met de montagehelper. Scenario's voor gepaarde counters, takedowns en hit stop komen in `RRCombatTestScene.cpp`, zodat ze op beide runtimes draaien.
- **Fase 07 - Robotprogressie**: voor de tweede UAF-proef levert een component op het personage de invoer van de beweging aan (`FRRLocomotionInput` en een vlag "er speelt een montage"); op UAF zet hetzelfde component de variabelen van het systeem.

## Hub (Robot Roguelite.md)

- Status: de combatcode is nagekeken tegen de zes UAF-regels; de montagehelper is gebouwd en getest (251 groen) en staat op de branch `claude/montage-naad-desktop`, klaar voor een PR.
