---
type: vault-update
project: Robot Roguelite
datum: 2026-12-20
onderwerp: Effectreferentie stof en puin
---

# Vault-update: effectreferentie stof en puin (20 dec 2026)

Geschreven in een cloudsessie, waar de vault niet bereikbaar is. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**20 dec 2026: Jonas' video over effecten vastgelegd als referentie.** Jonas gaf op 17 dec een video op als informatie voor het maken van effecten: [How to Trigger Dust Effects Blueprints and Sequencer](https://www.youtube.com/watch?v=DQuRb1Gpkq8) (2:53). De video toont stof en puin op de grond uit het VDB Dust Effects Pack, gestart vanuit de Level Blueprint en vanuit Sequencer. Handstralen komen er niet in voor. De referentie beschrijft de video met tijdstippen, de drie effecten (stofring, plaat die breekt, strook die openscheurt), de opbouw van het pack, een voorstel voor de lagen van een treffer, en wat dat betekent naast Jonas' zeven principes. Advies: alle effecten van het gevecht in Niagara, gestart door een notify in de montage. Vooraf gesimuleerd stof (VDB, in UE 5.9 nog experimenteel) is een kandidaat voor één of twee momenten per run, na een test op de laptop met de Niagara-versie als terugweg. Het pack uit de video zit niet in de Fab-bibliotheek en kopen is niet nodig. Er is niets gebouwd of in de editor getest. Verslag: `docs/referenties/effectreferentie-stof-en-puin.md`.

## Nieuwe notitie: Ontwerp/Effectreferentie stof en puin.md

Neem `docs/referenties/effectreferentie-stof-en-puin.md` over als notitie, met properties `type: referentie`, `status: vastgelegd`, `bijgewerkt: 2026-12-20`, en deze links:

- [[Robot Roguelite]] (hub)
- [[Vechtreferentie handstralen]] (de timing van de Gut Strike en de plek waar de handpalm vuurt)
- [[Vechtreferentie Iron Man]]
- [[Fab-catalogus]] (de zes VFX-packs onder "Gebruiken")
- de notitie met de UE 5.9-release notes

## Projectomschrijving (notitie bijwerken)

Onder "Principes voor beweging en gevoel", na de alinea over de taakverdeling tussen Kimodo en Unreal, komt deze alinea bij:

> Voor de effecten gaf Jonas op 17 dec 2026 een video op over stof en puin die vanuit een Blueprint en vanuit Sequencer gestart worden. Wat we ervan nemen, staat in [[Effectreferentie stof en puin]]: een treffer bestaat uit lagen (gloed, flits, inslag, schokgolf, stof, brokstukken) die elk op een notify in de montage starten en zichzelf opruimen. Het voorstel is om alle effecten van het gevecht in Niagara te maken en vooraf gesimuleerd stof (VDB) alleen te overwegen voor een zeldzame finisher, na een test op de laptop. Er is nog niets van gebouwd.

## Robot Roguelite.md (hub)

Bij de referenties: een link naar [[Effectreferentie stof en puin]].

Bij de open punten:

- De tijden per laag van een treffer afstellen in de editor zodra de eerste effecten gebouwd worden (fase 4 of 5).
- De zes VFX-packs uit de bibliotheek in de editor bekijken op bruikbare inslagen, flitsen en stralen. Een pack toevoegen vraagt Jonas' ja.
- Proef met één volumetrisch stofeffect naast een Niagara-versie, gemeten op de laptop met de PerfToolset, voor we VDB in een finisher gebruiken.

## Beslissingen.md

Geen nieuwe beslissing. Niagara voor het gevecht en VDB alleen voor een zeldzame finisher is een advies; Jonas heeft er nog niet over beslist.
