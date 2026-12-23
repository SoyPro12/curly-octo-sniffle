# Opdracht: 30_onderarm (tong, buizen, klemmen, polsringen)

Bouw `parts/30_onderarm.py` volgens `parts.json` -> `30_onderarm`. De onderarm is een bundel: een grijze hoofdbuis, twee stangen met messing hulzen en een dunne roestige stang, bij de elleboog bijeengehouden door een brede klemring en bij de pols door twee brede geklonken ringen met korte stangen ertussen. Bovenaan zit de tong die in de vork van de bovenarm draait, onderaan de kom waar de kogel van de hand in zit. Beelden: `views/sheet_hand.png` (de twee polsringen), `views/zij.png`, `views/voor.png`, `views/sheet_arm_zij.png`.

Alles hangt aan bot `lowerarm_r` (`armkit.tag`). Je bouwt rechtstreeks in de bouwruimte: de elleboog ligt op X 0.2777, de pols op X 0.5502.

Moet er zijn:
- tong: schijf r 0.0205 om de as Z door (0.2777, 0, 0), van Z -0.0215 tot 0.0215, boring r 0.0068; twee sleetringen op de zijvlakken.
- tonghals: van de schijf naar de buis, blok X 0.290 tot 0.312, Y en Z elk van -0.012 tot 0.012, vloeiend aangelast.
- hoofdbuis X 0.310 tot 0.478, r 0.014, met een huls r 0.0165 van 0.400 tot 0.450.
- twee zijstangen r 0.006 op hoek 45 en 135 (r 0.0235 van de as), X 0.333 tot 0.490, messing hulzen r 0.009 op 0.366 tot 0.396 (hoek 45) en 0.458 tot 0.474 (hoek 135). Ze beginnen geklemd in de boring van klem 2.
- één dunne stang r 0.003 op hoek 270 (r 0.020), X 0.363 tot 0.476, met halverwege een reparatie van gewikkeld ijzerdraad.
- klem 2: ring X 0.333 tot 0.363 met het middelpunt op Y +0.008, r 0.0245 tot 0.036 om dat middelpunt, zes klinknagels op de hoeken uit het item (**geen enkele tussen hoek 240 en 300**), een lip van twee oren met klembout aan de achterkant (tot Y 0.052, Z -0.006 tot 0.006), bus C_eind op het bovenvlak en de twee draadbusjes D op het ondervlak.
- polsklem A: brede ring X 0.476 tot 0.496, r 0.012 tot 0.033, acht klinknagels, vier uitsparingen op hoek 0, 90, 180 en 270 (elk 12 graden naar weerszijden, tussen r 0.025 en 0.029), twee draadbusjes D_eind op het bovenvlak.
- vier polsstangen r 0.003 op r 0.021, hoeken 45 + 90k, X 0.496 tot 0.512.
- polsas r 0.011 van X 0.478 tot 0.534.
- polsklem B: brede ring X 0.512 tot 0.532, r 0.011 tot 0.027, zes klinknagels, twee draadbusjes E op het voorvlak op r 0.022, hoek 270 en 134.
- polskom: X 0.532 tot 0.5465, r_uit 0.019, binnenvlak een bol r 0.0125 om (0.5502, 0, 0).

Blijf vrij: binnen 0.055 van de elleboog blijft alles tussen Z -0.0215 en +0.0215 (daarbuiten zitten de vorkplaten en de naaf). Buigkantregel: wat op afstand b onder de elleboog zit, steekt aan de voorkant (-Y) hoogstens 0.52 x b voor de as uit. Bij 125 graden buiging komt de voorrand van klem 2 tot op 1.6 mm van klem 1: hou de voorkant van klem 2 kaal, zonder iets dat uitsteekt. De kom stopt op X 0.5465; voorbij X 0.548 is alles van de hand.

Wat leest op een halve meter: de twee brede ringen met klinknagels en de stangetjes ertussen, messing naast roest, de klembout, de ijzerdraadreparatie. Wat faalt: drie kale evenwijdige cilinders, ringen zonder klinknagels, alles even roestig.

Meld: aantallen (zijstangen 2, dunne stang 1, klinknagels 6 en 8 en 6, polsstangen 4, busjes 1 + 2 + 2 + 2), de regel `[report]`, en het voorste punt (kleinste Y) per 2 cm tussen X 0.26 en 0.38.
