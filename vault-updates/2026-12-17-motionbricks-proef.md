---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: MotionBricks getest op de desktop
---

# Vault-update: MotionBricks getest op de desktop (17 dec 2026)

Geschreven op de desktop, waar de vault niet staat. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

Het eerste deel van deze update (MotionBricks onderzocht) is op 23 dec 2026 al in de vault verwerkt. Dit is de aanvulling over de proef, die toen nog op een open PR stond.

## Logboek.md (aanvulling bij de ingang "2026-12-17: MotionBricks onderzocht")

**Proef.** Jonas gaf zijn ja voor een kleine proef op de desktop (RTX 3090), zonder editor. MotionBricks is snel (ongeveer 2,2 ms per generatie in FP16, 0,7 GB videogeheugen) en draait precies tot de gevraagde hoek (90° en 180°, binnen 0,1°). Maar bij een draai op de plek glijden de voeten (mediaan ongeveer 20 cm/s, tegen 1,6 cm/s in echte mocap), en het model kiest uit zichzelf trage overgangen van 1,67 s. Conclusie: niet voor de snelle draai bij een doelwissel; die komt uit draai-aanvallen. Hooguit later voor rustig voetenwerk, met voet-IK in Unreal. De resultaten (BVH's, gifs, verslag) staan op de desktop in `C:\Users\Gebruiker\Claude projects\motionbricks-proef\resultaten`.

## Techniek/MotionBricks.md

Neem het nieuwe stuk "Proef op de desktop (17 dec 2026)" uit `docs/referenties/motionbricks.md` over, en de aangepaste zinnen in de inleiding en onder "Kort". Zet `status` op `getest`.

## Hulpmiddelen

De rij van MotionBricks: getest op de desktop op 17 dec 2026, niet voor de snelle draai bij een doelwissel, hooguit later voor rustig voetenwerk met voet-IK.

## Robot Roguelite.md (hub)

- Bij de proeven die op Jonas' ja wachten: MotionBricks weghalen.
- De regel bij [[MotionBricks]]: "getest: niet voor snelle draaien; eventueel later voetenwerk met voet-IK".
