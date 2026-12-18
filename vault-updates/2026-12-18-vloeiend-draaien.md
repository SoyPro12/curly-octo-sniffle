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

## Beslissingen.md

- **18 dec 2026, door Jonas**: de Game Animation Sample (GASP) van Epic is de vaste eerste bron voor animaties. Daarna komen de Fab-bibliotheek en Kimodo. GASP is gedownload op de desktop als UE 5.9-project in `C:\Users\Gebruiker\Documents\Unreal Projects\GameAnimationSample`; wat we gebruiken, migreren we naar het Game-project. Dit beantwoordt ook de open vraag over de bron van de draai-animaties.

## Techniek/Fab-catalogus (aanvulling bovenaan)

- Voor animaties eerst GASP, dan de catalogus.

## Techniek.md (aanvulling)

- 18 dec 2026: 104 GASP-animaties (draaien op de plek, pivots, draaien tijdens lopen en rennen, vertrekken in een nieuwe richting) staan omgezet naar ons skelet in `Content/GASP`. Het volledige sample blijft lokaal op de desktop.

## Roadmap.md (fase 3, 18 dec 2026)

- Draai-aanvallen klaar: zeven aanvallen per hoekvak van 45 graden (links, rechts, achter) die een GASP-draai laten overvloeien in de slag. Getest: elke slag raakt, Motion Warping draait hoogstens 20,5 graden bij, de capsule draait hoogstens 497 graden per seconde. Nog open: de draai zonder doelwit, inertiale blend, look-at van het hoofd, en spelen met Jonas.
