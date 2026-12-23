# Opdracht: 20_bovenarm (kooi, lampje, buizen, elleboogvork)

Bouw `parts/20_bovenarm.py` volgens `parts.json` -> `20_bovenarm`. Dit is het gezicht van de arm: de open kooi van geklonken stroken over de schouder met het zwak gloeiende oranje lampje op de buitenkant, daaronder de kraag waar een dikke grijze buis en twee stangen met messing hulzen uit komen, een klemring, en de vork van de elleboog met een ronde naafschijf op de buitenkant. Beelden: `views/sheet_schouder.png` (het belangrijkste), `views/zij.png`, `views/voor.png`, `views/sheet_arm_zij.png`.

Alles hangt aan bot `upperarm_r` (`armkit.tag`). De bouwruimte is hier de segmentruimte: de oorsprong is het schoudergewricht en X loopt langs de arm.

Moet er zijn:
- kogelpan: ring X 0.032 tot 0.050, r_uit 0.022, binnenvlak een bol r 0.0345 om de oorsprong.
- kraag: flens X 0.050 tot 0.062, r 0.020 tot 0.043, acht bouten op r 0.035.
- kooi: zes platte stroken (0.012 breed, 0.006 dik) op een bol om het gewricht, tussen r 0.054 en 0.060, klinknagels tot 0.062. Ze beginnen op de buitenrand van de kraag bij de hoeken 90, 130, 165, 195, 230 en 270 en lopen over de buitenkant van de schouder naar de kroonplaat (r 0.016, richting in het item). Twee dwarsbanden. **Geen metaal buiten 75 graden van de kapas k** (`armkit.kap_k()`): de kant van de romp en de bovenkant bij de hals blijven open. Tussen de stroken blijft de kooi open.
- lamp: op de buitenkant, middelpunt en richting in het item; geklonken ring r 0.016, bolle lens r 0.011 met materiaal `lamp_oranje` en `ob["keep_material"] = True`, hoogstens r 0.072 van het gewricht. Een plaatje tussen twee stroken draagt hem.
- hoofdbuis X 0.062 tot 0.236, r 0.0165, met een huls r 0.019 van 0.070 tot 0.105 en een lasnaad.
- twee zijstangen r 0.0075 op hoek 45 en 135 (r 0.0265 van de as), X 0.062 tot 0.222, elk met een messing huls r 0.0105 op een andere hoogte.
- twee dunne roestige stangen r 0.003 op hoek 250 en 290, X 0.062 tot 0.196, elk met een spanner; één is krom.
- klem 1: ring X 0.196 tot 0.222 met het middelpunt op Y +0.008, r 0.0325 tot 0.036, zes klinknagels, een lip met klembout aan de achterkant (hoek 90) tot r 0.046, met de bussen B en C.
- vork: brugblok X 0.226 tot 0.240 en twee platen op |Z| 0.0235 tot 0.0315, afgerond met r 0.022 om de pen.
- pen r 0.0065 langs Z door (0.2777, 0, 0), van Z -0.046 tot 0.040; naafschijf r 0.026 buiten (Z -0.044 tot -0.0315) met drie ringen en zes boutjes; zeskantmoer binnen.
- de bussen A_eind en B_eind op de punten uit de items.

Blijf vrij: binnen r 0.050 van het gewricht is alles van de schouderbasis, behalve je kogelpan. De steel van de basis (r 0.014) steekt door de schil van je kooi op 180 graden van k. Tussen de vorkplaten is vanaf X 0.240 alles van de onderarm. Buigkantregel: wat op afstand a boven de elleboog zit, steekt aan de voorkant (-Y) hoogstens 0.52 x a voor de as uit. De onderarm vouwt naar -Y tot 125 graden: hou de voorkant onder klem 1 leeg.

Wat leest op een halve meter: de stroken die elkaar kruisen met klinknagels, de gloed van het lampje op het roestige metaal eromheen, de ringen van de naafschijf, de overgang van staal naar messing. Wat faalt: zes identieke stroken, een lange gladde buis, een klem zonder bout, een kooi die als een dichte schaal leest.

Meld: aantallen (stroken 6, banden 2, kraagbouten 8, zijstangen 2, dunne stangen 2, klinknagels van de klem 6, ringen van de naaf 3), de regel `[report]`, de grootste hoek van kooimetaal tot k, en het voorste punt (kleinste Y) per 2 cm tussen X 0.19 en 0.30.
