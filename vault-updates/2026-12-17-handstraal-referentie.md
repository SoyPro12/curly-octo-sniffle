---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: Referentie voor aanvallen met handstralen
---

# Vault-update: referentie voor aanvallen met handstralen (17 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

17 dec 2026: Jonas gaf eigen referentiemateriaal voor aanvallen met handstralen (teksten en twee afbeeldingen uit ChatGPT). Vastgelegd in `docs/referenties/vechtreferentie-handstralen.md`. De elf aanvallen en drie hitreacties staan als testgevallen H1 tot H11 en R1 tot R3 in de promptstudie van Kimodo.

## Nieuwe notitie: Vechtreferentie handstralen

Neem `docs/referenties/vechtreferentie-handstralen.md` over, met de twee afbeeldingen (`vechtreferentie-handstralen-finishers.jpg` en `vechtreferentie-handstralen-concepten.jpg`). Link ze vanuit de hubnotitie "Robot Roguelite", vanuit "Vechtreferentie Iron Man" en vanuit "Kimodo prompten".

Kern:

- De slag raakt niet: de open handpalm vuurt op ongeveer 30 cm van de vijand.
- Repulsor Gut Strike: 0,8 seconden, van aanzet tot vuren 0,3 seconden.
- Vier finishers: A en C als lichte tegenaanval, B als launcher, D als zware finisher.
- Zes concepten waarin de stralen deel zijn van de beweging (ontwijken, springen, afstand maken).
- "Repulsor" is een woord van Marvel; in de game heet het een handstraal. Het pak en de kleuren uit de afbeeldingen zijn geen ontwerp.

## Projectomschrijving (notitie bijwerken)

- "Uiterlijk en stijl": nieuwe alinea over de referentie voor handstralen.
- "Kernmechanieken": nieuw punt "Launchers en luchtcombo's" (ontwerpkeuze, 17 dec 2026).
- "Open vragen": "Komen er launchers en luchtcombo's?" is beantwoord met ja (Jonas, 17 dec 2026). Nieuwe open vraag: hoe passen ze in het freeflow-systeem (invoer, tijd in de lucht, combo-teller, fase)? Voorstel: fase 5.

## Beslissingen (nieuwe ingang)

17 dec 2026: launchers en luchtcombo's komen in de game (Jonas). De uitwerking ligt nog open.

## Kimodo prompten (notitie bijwerken)

- Nieuwe sectie "Testgevallen uit de handstraal-referentie" (H1 tot H11, R1 tot R3).
- Woordenschat: "slide" is een danspas, "push" is duwen tegen een voorwerp of opdrukken; "dive", "somersault" en "shove" komen niet voor. Wel bruikbaar: "jumps backward", "does a back flip", "rolls on the ground to their side and then stands back up", "jumps in the air, spins, and falls down".
- Het meetscript is `Tools/EditorScripts/kimodo_promptstudie.py`.

## Combat-principes van Jonas (17 dec 2026)

Nieuwe sectie "Principes voor beweging en gevoel" in de projectomschrijving, onder het combatsysteem. Zet ze ook in de notitie over combat en in "Beslissingen":

- Geen terugkeer naar idle tussen opeenvolgende aanvallen.
- Het hoofd draait alvast naar de volgende tegenstander.
- De heupen initiëren krachtige aanvallen.
- Ontwijkingen gaan rechtstreeks over in tegenaanvallen.
- De handstralen vuren ongeveer 30 cm voor lichamelijk contact.
- De robot beweegt atletisch, met korte mechanische versnellingen.
- De camera komt dichterbij tijdens bijzondere finishers.

Taakverdeling: Kimodo maakt de bewegingen van het lichaam; energie-effecten, reacties op een treffer en camerabewegingen worden apart in Unreal uitgewerkt. In "Kimodo prompten": nieuwe regel 9 en de sectie "Wat Kimodo doet en wat Unreal doet", met twee nieuwe metingen (`hips_lead_s`, `strike_snap`) en de proeven P11 en P12. Het testplan telt nu 55 generaties.
