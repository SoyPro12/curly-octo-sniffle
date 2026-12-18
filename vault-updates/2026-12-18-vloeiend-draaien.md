---
type: vault-update
project: Robot Roguelite
datum: 2026-12-18
onderwerp: Vloeiend draaien naar een nieuw doelwit
---

# Vault-update: vloeiend draaien (18 dec 2026)

Geschreven op de desktop. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand. Bron: `docs/specs/fase-3-draaien.md` en `docs/projectomschrijving.md` (principes voor beweging en gevoel).

## Principes (notitie Combat of hub)

- Boven alle principes staat vloeiendheid (Jonas, 17 dec 2026, na het spelen van fase 3): aanvallen, ontwijken en voetenwerk lopen natuurlijk in elkaar over. Een draai naar een nieuw doelwit past bij de hoek (tot 360 graden) en de eerste aanval volgt er zonder naad uit.

## Fase 3 - Doelselectie.md (aanvulling)

- Jonas' feedback na het spelen: de draai bij een doelwissel is te stroef. Nu draait Skew Warp de capsule terwijl de animatie een slag recht vooruit toont, en zonder doelwit draait het personage in één frame.
- Aanpak (spec `fase-3-draaien.md`): draai-aanvallen per hoekvak (90 links, 90 rechts, 180) met de draai in het lichaam, heupen eerst; een draai-animatie ook zonder doelwit; inertiale blends tussen montages; het hoofd kijkt al naar het volgende doelwit.
- Bron van de draai-animaties: voorstel GASP (vraagt Jonas' ja voor de download), Kimodo ernaast. MotionBricks blijft in beeld voor rustig voetenwerk, niet voor de snelle draai (proef van 17 dec: glijdende voeten, 1,67 s).

## Open vragen

- Welke bron voor de draai-animaties: GASP downloaden, Flexible Combat System - Basic toevoegen, of alleen Kimodo?
