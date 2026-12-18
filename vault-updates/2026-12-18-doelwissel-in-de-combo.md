---
type: logboek
project: Robot Roguelite
bijgewerkt: 2026-12-18
---
# Vault-update: doelwissel midden in de combo (18 dec 2026)

Voor [[Logboek]] en de hub [[Robot Roguelite]], open punten bij fase 3.

- Jonas meldde dat de animaties bij een doelwissel midden in de combo slecht zijn. Onderzocht hoe Arkham, Absolver/Sifu, God of War en Assassin's Creed dit doen.
- Oorzaak bij ons: alleen stap 1 heeft draai-aanvallen; Skew Warp draait over de hele slag; aanvalsmontages mengen 0,25 s lineair in; de draai-aanvallen beginnen uit stilstand.
- Voorstel, in volgorde: (1) draai klaar in de aanloop met `warp_rotation_time_multiplier`; (2) inertiale blend-in van 0,1 tot 0,15 s; (3) richtingsvarianten voor stap 2 en 3 die beginnen in de eindpose van de vorige slag (zoals de houdingen van Absolver); (4) Pose Search als proef; (5) look-at van het hoofd.
- Verslag in de repo: `docs/referenties/doelwissel-in-de-combo.md`. Nog niets gebouwd; wacht op Jonas' keuze.
- Jonas' ja (18 dec): Kimodo regisseren (pose-sleutel op frame 0 met de eindpose van de vorige slag, root-sleutel met de draaihoek, beschrijving met het ledemaat) en UAF AnimGen meenemen als bron voor de richtingsvarianten. Uitgewerkt in het verslag; nog niet gebouwd.
