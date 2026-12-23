---
type: vault-update
project: Robot Roguelite
onderwerp: Personage LV 01, robotarm in delen en blinde keuring
datum: 2026-12-23
repo: soypro12/curly-octo-sniffle
branch: claude/project-thread-h7cawh
---

# Personage LV 01: robotarm in delen en blinde keuring

Te verwerken in de vault (map Game) door de eerstvolgende sessie op de laptop. Verwijder dit bestand daarna.

## Logboek

> [!note] 23 dec 2026, avond
> - Het hoofd kreeg twee rondes van Opus. De maten kloppen op enkele millimeters, de gelijkenis nog niet. Jonas koos "eerst meer gelijkenis" en gaf twee kale portretten (voor en rechterprofiel). De derde ronde loopt tegen die beelden.
> - Jonas vroeg om de skill blender-by-parts te gebruiken voor de definitieve robotarm en om de blinde keuring ook voor het hoofd over te nemen. De scripts zijn nagelezen en getest op Blender 5.3.1.
> - De robotarm heeft een maatbestand: vijf delen, 50 onderdelen, elk aan een bot van Manny. De draaipunten komen uit Manny's skelet en de keten geeft Manny's rustpose terug op 0,0 mm.
> - Blender draait nu ook in de cloud (de bpy-module 5.3.1, zonder videokaart). De arm wordt daar gebouwd, zodat de Blender op de desktop vrij blijft voor het hoofd.

## Beslissingen

- **Kaak, kin en wenkbrauwen van het hoofd** (Jonas, 23 dec): "De kaaklijn moet steviger en mannelijker zijn evenals zijn kin die zou ook stevig en puntiger moeten zijn. De wenkbrauwen moet je ook eens bekijken". De twee kale portretten zijn vanaf nu de hoofdbron voor het hoofd; waar ze de oudere beelden tegenspreken, winnen ze.
- **Blender-by-parts voor de robotarm** (Jonas, 23 dec, "do it"). Alleen de werkwijze en de lokale scripts; de map voor gehuurde videokaarten is weggelaten en er wordt niets gehuurd.
- **Blinde keuring** voor de arm en het hoofd: verse agents die geen eerdere ronde zagen, beoordelen referentie en render naast elkaar. De regel voor geslaagd ligt vooraf vast. Geslaagd betekent klaar om aan Jonas te tonen.

## Techniek

Voor [[Architectuur]] of een nieuwe notitie `Techniek/Personage LV 01`:

- De arm wordt gebouwd in een bouwruimte waarin hij gestrekt langs één as ligt: Manny's rustpose met alleen de elleboog gestrekt. Elk object hangt star aan één bot; terug naar Manny is één matrix per bot (`kaders.json`).
- Bij elk gewricht legt het maatbestand vast welke ruimte van wie is. De elleboog vouwt schoon dicht tot 125 graden, de schouder draait schoon tot 60 graden uit de ruststand. `pose_check.py` meet negentien standen na.
- De kooi over de schouder beweegt mee met de bovenarm en is open naar de romp, anders slaat ze bij het heffen tegen de steel van het gewricht.
- Rolverdeling: Fable schrijft het maatbestand en de opdrachten, een verse inspecteur rekent na, Opus bouwt één deel per bouwer, verse juryleden keuren.

## Hub

- Status personage LV 01: taak 2 (hoofd) en taak 4 (robotarm) lopen naast elkaar.
- Open: de batterij, de slang naar de schouder en de nekkabels wachten op het lichaam en de riem.
- Open: de twee kale portretten staan nog niet in de repo (Git LFS kan niet vanuit de cloud).
