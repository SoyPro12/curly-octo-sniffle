---
type: vault-update
project: Robot Roguelite
datum: 2026-12-19
onderwerp: Gunslinger als freeflow op afstand
---

# Vault-update: gunslinger (19 dec 2026)

Geschreven in een cloud-sessie. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand. Bron: `docs/specs/fase-9-gunslinger.md` en `docs/projectomschrijving.md` (Klassen, Besturing, roadmap, open vragen).

## Beslissingen.md

- **19 dec 2026, door Jonas**: de gunslinger werkt zoals het dronken zwaard van The Fanatic in Phantom Blade Zero (The Fanatic's Broken Blade): de mechaniek van melee, maar de slagen komen aan op afstand.
- **19 dec 2026, door Jonas**: in plaats van tipsy te worden door te drinken, moet de gunslinger herladen.
- **19 dec 2026, door Jonas**: de hele cyclus komt erin, dus ook overdrive (automatisch ontwijken, trager bewegen) en een kogelstorm als afsluiter.

## Ontwerp/Klassen (of de notitie over de gunslinger)

- Zelfde freeflow als de andere klassen: de stick kiest het doelwit, X en Y lopen door een combo met hetzelfde ritme. Geen warp naar de vijand: de warp draait alleen het lichaam. Elke aanval is een schot (hitscan), gespeeld als een slag met het hele lichaam (gun kata).
- Schade neemt af boven middelafstand (voorstel: vol tot 8 m, de helft vanaf 15 m), zoals de vliegende zwaarden in Phantom Blade Zero.
- Zwakte blijft melee van dichtbij: een kolfslag of trap om ruimte te maken.
- Beslist: waar het zwaard drinkt om tipsy te worden, moet de gunslinger herladen. Leeg: alleen kolfslag of trap. Herladen (ingedrukt houden, te onderbreken). Geladen: freeflow op afstand.
- Beslist (hele cyclus): overdrive (sterkere schoten, automatisch ontwijken, trager bewegen) en een kogelstorm die het magazijn leegt.

## Roadmap

- Fase 9 Gunslinger: status "Ontwerp (19 dec 2026)". Ontwerp in `docs/specs/fase-9-gunslinger.md`.

## Open vragen

- Hoe weert hij aanvallen af? Voorstel: ontwijken dat overgaat in een tegenschot, automatisch ontwijken in overdrive.
- Is de kogelstorm de speciale schot-takedown (Y+B)?
- Bereik en beste afstand; welk wapen (twee pistolen, revolver, futuristisch).

## Logboek.md

- 19 dec 2026: ontwerp van de gunslinger vastgelegd naar Jonas' keuze voor het dronken zwaard uit Phantom Blade Zero.
