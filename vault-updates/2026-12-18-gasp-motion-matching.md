---
type: vault-update
project: Robot Roguelite
datum: 2026-12-18
onderwerp: Beweging van de speler op GASP met Motion Matching
---

# Vault-update: GASP Motion Matching (18 dec 2026)

Geschreven op de desktop. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand. Bron: `docs/specs/gasp-motion-matching.md` (sectie Resultaat) en `docs/projectomschrijving.md` (Animatie, Contextuele animaties, roadmap fase 7).

## Techniek/Animatie (aanvulling)

- Sinds 18 dec 2026 beweegt de speler met Motion Matching: stilstaan, wandelen, rennen, starts, stops, pivots, draaien en springen komen uit de Game Animation Sample (464 animaties, geretarget naar `SK_Mannequin`, in zes Pose Search-databases).
- `ABP_PlayerMotionMatching` volgt de anim-keten van GASP: Motion Matching, DefaultSlot (de aanvallen blijven montages met Motion Warping), Offset Root Bone, Foot Placement en Leg IK. De Control Rig voor voet-IK is weg.
- Welke database speelt en met welke instellingen, staat in de data asset `DA_RR_LocomotionSet` (C++ `URRLocomotionSet`). Zo kan fase 7 per robotniveau een eigen set krijgen, en is het overzetbaar naar UAF.
- De speler beweegt met de waarden van GASP: versnelling 800, wrijving 5.
- Gemeten: voetglijden gemiddeld 1,1 cm per contact (zonder Foot Placement 12,6 cm); één kort contact in een volle pivot op topsnelheid glijdt nog 15,5 cm. Geen knip van lopen naar een slag en terug (bekken hoogstens 3 cm per frame). 107 van 107 tests groen.
- Grootte: 391 nieuwe bestanden, 364 MiB (382 MB) Git LFS, binnen de grens van 500 MB.

## Fase 7 - Robotprogressie (aanvulling)

- De Motion Matching zelf staat er al. Wat fase 7 nog doet: een eigen locomotionset per robotniveau (mank op level 1, strak op level 10).

## Open vragen

- De pivot glijdt nog 15,5 cm in één contact. Kandidaten: de draai van de capsule de trajectory laten volgen, pivots in een eigen database. Eerst Jonas' playtest.

## Hulpmiddelen (aanvulling)

- Plugins sinds 18 dec 2026 in het project: Pose Search, Animation Warping, Curve Expression (experimenteel), en de eigen editorplugin RRPoseSearchTools.

## Beslissingen.md

- **18 dec 2026, door Jonas**: counters (fase 4), takedowns en finishers (fase 5) gebruiken Motion Matched Interactions uit GASP, te beginnen met de takedowns die GASP al heeft. De gewone slagen van de combo blijven losse montages met Motion Warping, zoals in de Arkham-games. De Contextual Animation-plugin is de terugvaloptie.

## Fase 4 - Vijanden en Fase 5 - Freeflow compleet (aanvulling)

- Gepaarde counters (fase 4) en takedowns, grondtakedowns en finishers (fase 5) via Motion Matched Interactions (`PoseSearchInteractionAsset` per paar aanvaller/vijand).
