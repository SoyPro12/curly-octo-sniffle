---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: Kimodo-promptstudie gemeten
---

# Vault-update: Kimodo-promptstudie gemeten (17 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**17 dec 2026: de Kimodo-promptstudie is gemeten.** Op de desktop is het model gedownload (ongeveer 18 GB) en zijn 63 zinnen gegenereerd en gemeten: het testplan uit de richtlijn plus acht vervolggevallen. Het eerste laden crashte met de tekstencoder op de CPU door te weinig werkgeheugen; met de encoder op de videokaart werkte het, en daarna is de instelling teruggezet. De belangrijkste uitkomsten: "A person in a fighting stance" laat een slag eerder inzetten en de heupen voorgaan; geen bijwoord maakt een slag sneller, dus de snelheid komt uit de montage; twee slagen zonder idle ertussen komen uit één zin van 2 seconden; een ontwijking met tegenaanval lukt niet goed in één animatie en wordt twee animaties die Unreal koppelt; reacties, vallen en de gebroken gang werken. De animaties zijn gemeten en nog niet bekeken.

## Nieuwe notitie: Techniek/Kimodo-promptstudie 17 dec 2026.md

Neem `docs/referenties/kimodo-promptstudie-2026-12-17.md` over als notitie, met deze links:

- [[Robot Roguelite]] (hub)
- [[Kimodo prompten]]
- [[Vechtreferentie Iron Man]]
- [[Referentie handstralen]] of de notitie waar de handstraal-referentie staat

## Techniek/Kimodo prompten.md

Vervang de inhoud door de nieuwe versie van `docs/referenties/kimodo-prompting.md`. Wat veranderde:

- De regels in het kort zijn er nu 14 en bijna alle aanvalsregels zijn gemeten: gevechtshouding vooraan, bijwoorden geven geen snelheid, 2 seconden voor een slag of combo, twee slagen in één zin, ontwijking en counter als twee animaties, 4 tot 8 versies en kiezen op de cijfers.
- De tabel van de principes heeft een kolom met wat gemeten is.
- De tabel met zinnen per soort beweging heeft nu cijfers bij elke zin, met nieuwe zinnen voor de combo, de handstraal en de ontwijking met tegenaanval.
- De testgevallen uit beide referenties hebben een kolom met het resultaat, en het testplan een kolom met het antwoord.
- Bij de instellingen staat dat de tekstencoder op de desktop op de videokaart moet, met Jonas' ja.

## Projectomschrijving.md

Onder "Principes voor beweging en gevoel" staat een nieuwe alinea: twee slagen zonder idle komen uit één beschrijving van Kimodo, een ontwijking en de counter worden twee animaties die het combovenster koppelt, en de korte versnellingen komen uit de afspeelsnelheid in de montage.

## Hulpmiddelen of findings

In `findings.md` staat een nieuw stuk "Kimodo op de desktop: de promptstudie (17 dec 2026)": de crash met de encoder op de CPU, de tijden met de encoder op de videokaart, en hoe `execute_python` via Unreal MCP aangeroepen wordt zonder de tools van de repo.
