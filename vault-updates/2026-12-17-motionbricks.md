---
type: vault-update
project: Robot Roguelite
datum: 2026-12-17
onderwerp: MotionBricks onderzocht
---

# Vault-update: MotionBricks onderzocht (17 dec 2026)

Geschreven in een cloudsessie, waar de vault niet bereikbaar is. De eerstvolgende sessie op de laptop verwerkt dit in de vault (map `Game`) en verwijdert dit bestand.

## Logboek.md (nieuwe ingang)

**17 dec 2026: MotionBricks onderzocht voor vloeiende overgangen.** Jonas vroeg of NVIDIA MotionBricks helpt met zijn topprioriteit: animaties die in elkaar overlopen, en een draai bij een doelwissel die per hoek past. MotionBricks vult beweging in tussen vier recente poses en een tot vier doelposes, in een paar milliseconden op een sterke NVIDIA-kaart. Openbaar zijn een Python-runtime met TensorRT en ONNX-modellen op het SOMA-skelet; de Unreal-plugin uit de paper is niet vrijgegeven. Advies: het draaiprobleem in fase 3 oplossen met draai-aanvallen per hoekvak, een gespreide rotatie-warp, inertialisatie en eventueel Motion Matching voor het voetenwerk. MotionBricks eventueel als offline bron van overgangsanimaties naast Kimodo, na een kleine proef op de desktop (vraagt Jonas' ja voor de downloads). Verslag: `docs/referenties/motionbricks.md`.

## Nieuwe notitie: Techniek/MotionBricks.md

Neem `docs/referenties/motionbricks.md` over als notitie, met properties `type: techniek`, `status: onderzocht`, en deze links:

- [[Robot Roguelite]] (hub)
- [[Kimodo prompten]] en de notitie met het Kimodo-verslag van 16 dec 2026
- [[Hulpmiddelen]]

## Robot Roguelite.md (hub)

Bij de open punten: "Proef MotionBricks als bron van draai-overgangen (wacht op Jonas' ja voor de downloads)".

## Aanvulling: proef op de desktop (17 dec 2026, later op de dag)

Voeg toe aan de Logboek-ingang en aan de notitie Techniek/MotionBricks:

Jonas gaf zijn ja voor een kleine proef op de desktop (RTX 3090), zonder editor. MotionBricks is snel (ongeveer 2,2 ms per generatie in FP16, 0,7 GB videogeheugen) en draait precies tot de gevraagde hoek (90° en 180°, binnen 0,1°). Maar bij een draai op de plek glijden de voeten (mediaan ongeveer 20 cm/s, tegen 1,6 cm/s in echte mocap), en het model kiest uit zichzelf trage overgangen van 1,67 s. Conclusie: niet voor de snelle draai bij een doelwissel; die komt in fase 3 uit draai-aanvallen. Hooguit later voor rustig voetenwerk, met voet-IK in Unreal. De resultaten (BVH's, gifs, verslag) staan op de desktop in `C:\Users\Gebruiker\Claude projects\motionbricks-proef\resultaten`.

In de hub: het open punt "Proef MotionBricks" vervangen door "MotionBricks getest: niet voor snelle draaien; eventueel later voetenwerk met voet-IK".
