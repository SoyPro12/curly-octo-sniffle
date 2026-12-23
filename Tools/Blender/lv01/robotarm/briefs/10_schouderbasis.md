# Opdracht: 10_schouderbasis (wat aan de romp vastzit)

Bouw `parts/10_schouderbasis.py` volgens `parts.json` -> `10_schouderbasis`. Dit is het stuk van de prothese dat op de schouderstomp van de man zit en niet meebeweegt met de arm: een versleten kom, een flens, een korte steel met twee tandwielen en de stalen kogel waar de hele arm om draait. Door de open kooi van de bovenarm heen zie je de kogel en de tandwielen; ze moeten eruitzien als het gewricht van een oude machine, niet als een gladde bol op een stokje. Beelden: `views/sheet_schouder.png` (rechts van de kooi zie je de tandwielen en platen tegen het lichaam), `views/zij.png`, `views/achter.png`.

Alles hangt aan bot `clavicle_r` (`armkit.tag`). De as van dit deel is de richting c van het gewricht naar de romp: gebruik `armkit.langs_c(d, r, deg)` voor punten en `armkit.naar_c()` om een schijf of cilinder die je om Z gebouwd hebt langs c te zetten.

Moet er zijn:
- kogel: bol r 0.034 om (0, 0, 0), gesleten staal met een paar krassen en een smeernippel.
- steel: r 0.014 langs c van 0.030 tot 0.072, met een kraagje waar hij in de flens gaat.
- twee tandwielen om de steel: groot (18 tanden, r 0.024, van 0.038 tot 0.042 langs c) en klein in messing (12 tanden, r 0.016, van 0.044 tot 0.047). Echte tanden, een spie of stelschroef, één tand afgebroken.
- basisflens: schijf r 0.040 van 0.072 tot 0.080 langs c, acht bouten op r 0.032 aan de kant van het gewricht (kop r 0.0035, 0.003 hoog), elk met een ring; twee bouten zijn anders dan de rest.
- stompkom: afgeknotte kegel van 0.080 (r 0.040) tot 0.105 (r 0.055), wand 0.004, hol naar de romp, met drie klinknagelstroken en een rafelige leren rand die hoogstens 0.002 buiten de komwand steekt.
- tophaak: D-ring (ring r 0.016, buis r 0.004) op een platte lip (0.012 breed, 0.004 dik) op de bovenrand van de flens. Voet, ringmidden en top staan in het item: de top is het hoogste punt van de ring, 0.045 boven de voet, en de ring ligt in het vlak van 'omhoog' en c.
- vier bussen op de rand van de flens, elk met zijn as radiaal naar buiten, op de punten uit het item (`op` is het midden van de voet): SA (daar begint een kabel), N1 en N2 met een dopje, H als slangtule.

Blijf vrij: wat tussen r 0.050 en r 0.072 van het gewricht ligt, is van de kooi van de bovenarm, behalve je steel. Binnen r 0.050 blijf je binnen 36 graden van c, behalve met de kogel zelf. De volledige regel staat in `beweging.schouder`. De kogelpan van de bovenarm ligt tegen de kogel aan de kant van +X (binnenstraal 0.0345): laat daar niets uitsteken.

Wat leest op een halve meter: tanden die licht vangen, boutkoppen met ringen, de naad tussen kom en flens, roest in de hoeken. Wat faalt: een gladde bol, een kale schijf, tandwielen als platte schijven.

Meld: aantallen (bouten 8, tanden 18 en 12, bussen 4), de regel `[report]`, en de grootste afstand van elk item tot het gewricht.
