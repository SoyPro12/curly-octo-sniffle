# Bouwlog robotarm LV 01

Methode: blender-by-parts (github.com/cth9191/blender-to-web, MIT, zie `LICENSE-blender-by-parts`). De map `farm/` voor gehuurde videokaarten is weggelaten: alles draait op de processor van de cloudsessie met de bpy-module 5.3.1. Eigen toevoegingen: `armkit.py`, `kaders.json`, `tools/kaders_uit_manny.py`, `tools/romp_uit_manny.py`, `tools/bot_check.py`, `tools/pose_check.py`, `parts/06_romp.py`, `parts/07_botten.py`, en `[pose]` en `[bot]` in de regels die `tools/bl.py` toont.

## 23 dec 2026

- 19:53 UTC: Jonas zegt "do it" op het voorstel om de methode te gebruiken voor de robotarm en de blinde keuring over te nemen voor het hoofd.
- 19:58: scripts en install.py nagelezen; proefvoorwerp (baken) gebouwd, gerenderd en gecontroleerd op Blender 5.3.1.
- 20:05: `kaders.json` uit Manny's skelet. Controle: de keten van 23 botten geeft Manny's rustpose terug op 0,0 mm.
- 20:10: `parts.json` v1 (vijf delen, 50 onderdelen). `envelope_check`: 0 problemen, 7 paren delen ruimte (met opzet: gewrichten en kabels).
- 20:14: verse inspecteur gestart op `parts.json`. `RULES.md`, `SCORE.md` en de vijf opdrachten geschreven.
