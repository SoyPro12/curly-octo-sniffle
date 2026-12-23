# Bouwlog robotarm LV 01

Methode: blender-by-parts (github.com/cth9191/blender-to-web, MIT, zie `LICENSE-blender-by-parts`). De map `farm/` voor gehuurde videokaarten is weggelaten: alles draait op de processor van de cloudsessie met de bpy-module 5.3.1. Eigen toevoegingen: `armkit.py`, `kaders.json`, `tools/kaders_uit_manny.py`, `tools/romp_uit_manny.py`, `tools/bot_check.py`, `tools/pose_check.py`, `parts/06_romp.py`, `parts/07_botten.py`, en `[pose]` en `[bot]` in de regels die `tools/bl.py` toont.

## 23 dec 2026

- 19:53 UTC: Jonas zegt "do it" op het voorstel om de methode te gebruiken voor de robotarm en de blinde keuring over te nemen voor het hoofd.
- 19:58: scripts en install.py nagelezen; proefvoorwerp (baken) gebouwd, gerenderd en gecontroleerd op Blender 5.3.1.
- 20:05: `kaders.json` uit Manny's skelet. Controle: de keten van 23 botten geeft Manny's rustpose terug op 0,0 mm.
- 20:10: `parts.json` v1 (vijf delen, 50 onderdelen). `envelope_check`: 0 problemen, 7 paren delen ruimte (met opzet: gewrichten en kabels).
- 20:14: verse inspecteur gestart op `parts.json`. `RULES.md`, `SCORE.md` en de vijf opdrachten geschreven.
- 20:47: verslag van de inspecteur (`review/parts-check-v1.md`): FIX FIRST, 20 bevindingen en 13 ontbrekende getallen. De gewrichten zelf klopten. Fout waren: de hoofdbuis die de kraag niet raakte, twee klemmen die om de bundel zweefden, de duim die in greep en vuist door de vingers ging, middenhandstangen door de lip van het eerste kootje, wangen van buurvingers die elkaar raakten, een schouderregel die vijf items niet volgden, en bussen die voor twee derde in het metaal zaten.
- 20:58: `parts.json` v2 met zijn getallen (v1 staat in `review/parts-v1.json`). Zelf toegevoegd waar hij een getal miste: de lip en de klinknagels van de klemmen, de dwarsbanden en de kroonplaat van de kooi, de opbouw van de lamp, de ringen van de naafschijf, de armen en schroefkoppen van de kootjes, tussenpunten en lengtes van de kabels. `envelope_check`: 0 problemen. De vingerstanden in `tools/pose_check.py` zijn gelijkgetrokken met het maatbestand, en het script ziet nu ook een deel dat helemaal binnen een deel van een ander bot ligt (getest met een proefscène). De opdrachten en `RULES.md` zijn bijgewerkt.
- 21:00: tweede verse inspecteur op v2 (verslag komt in `review/parts-check.md`), en tegelijk de vijf bouwers gestart. Komt de inspecteur nog met getallen, dan krijgen de bouwers die als correctie.
