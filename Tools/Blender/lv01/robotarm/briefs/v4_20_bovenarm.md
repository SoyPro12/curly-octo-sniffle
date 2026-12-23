# Opdracht v4: 20_bovenarm

Bestand: `parts/20_bovenarm.py`. Bot: `upperarm_r`. Beelden: `views/sheet_schouder.png` (het belangrijkste), `views/sheet_arm_voor.png`, `views/sheet_arm_zij.png`.

Wat de jury zag: "één dikke pijp met kragen", "de kooi is een dichtgebonden bolletje met een grote felle koepel erop", "de elleboog is een schone vork met een gedraaide trommel". Wat de sheet toont: een hoekig, geklonken schouderhuis van platte stroken met het lampje verzonken in een plaat, daaronder een zware band waar drie ongelijke buizen uit komen met lucht ertussen, bijeengehouden door banden van gebogen plaat.

Nieuw of gewijzigd (alle maten in `parts.json`):
- **kraag**: dikke schijf X 0.050 tot 0.066, r 0.043, zonder middengat, met drie gaten voor de buizen, acht bouten op het ondervlak (nu X 0.066) en klinknagels, een las en een deuk op de rand.
- **kooi**: schil r 0.062 tot 0.069 (klinknagels tot 0.071), binnen 72 graden van k. Vijf stroken van ongelijke breedte, voet op de buitenrand van het bovenvlak van de kraag bij de hoeken 92, 134, 180, 222 en 268, einde onder de lampplaat. Eén dwarsband. Openingen van minstens 16 mm tussen de stroken: de kooi moet open lezen, je ziet erdoor naar de kogel en het tandwiel.
- **lampplaat**: vlakke plaat 0.050 bij 0.040, 0.005 dik, rakend aan de bol r 0.071 in de richting uit het item. Vervangt de kroonplaat.
- **lamp**: ring r 0.0095 en 2 mm hoog, lens r 0.0062, hoogstens 1 mm boven de ring. `lamp_oranje`, `ob["keep_material"] = True`. Vuil glas, zwakke gloed.
- **kooimechaniek**: een tandwiel (14 tanden, r 0.012) op een beugel binnen de kooi, in de schil r 0.053 tot 0.061, zichtbaar door de opening tussen de stroken 134 en 180.
- **buis A, B en C** in plaats van de hoofdbuis en de zijstangen: assen en stralen in de items. A grijs staal met een huls, B roestig met een messing huls, C een cilinder die op X 0.152 overgaat in een dunnere stang, met een messing wartel. Ze steken 6 mm in de kraag en eindigen in het brugblok. Tussen de buizen blijft het midden open.
- **dunne stangen**: nu op r 0.026 (hoek 250 en 290), van X 0.066 tot 0.196, spanners op X 0.138 en 0.160.
- **klem 0** (nieuw): band r 0.0255 tot 0.030, X 0.100 tot 0.112, 6 graden scheef om een as evenwijdig aan Z door (0.106, 0, 0), met drie zadels, een oor op hoek 60 en bus A_eind op (0.106, 0, -0.030).
- **klem 1**: een zadelplaat in de boring (X 0.204 tot 0.210). Verder ongewijzigd.
- **vork**: een opgelaste herstelplaat op de achterkant van het brugblok. **naafschijf**: twintig tanden op de buitenste 4 mm van de rand (r 0.028) en één te grote zeskantbout.

Ongewijzigd, laat staan: kogelpan, klem 1 (maat, plaats, lip, klinknagels, bussen B en C), vork, pen, penmoer, de ringen en boutjes van de naafschijf, bus B_eind. Vervalt: de hoofdbuis met haar huls, de twee zijstangen, de kroonplaat, de tweede dwarsband, de zesde strook, bus A_eind op de huls.

Blijf vrij: de regel van de schouder in `beweging.schouder` (de zones zijn veranderd, lees hem). De kooi is groter dan in v3 en komt bij het zwaaien dichter bij de tophaak en de flens van de romp: draai `tools/pose_check.py` met `--parts 10,20` en lees de schouderstanden. Botst het, maak dan de kap kleiner (halve hoek) of de lampplaat korter, en meld het. De buigkantregel bij de elleboog geldt onverkort: de voorkant van klem 1 en alles eronder blijft kaal.

Faalt: een kooi die als schaal of als bol leest, vijf gelijke stroken, drie buizen die tegen elkaar liggen zodat ze weer één koker vormen, gladde gedraaide banden, een lamp als knop.

Meld ook: de grootste hoek van kooimetaal en van de lampplaat tot k, de grootste afstand van de lampplaat tot het gewricht, de kleinste lucht tussen elk paar buizen, en het voorste punt (kleinste Y) per 2 cm tussen X 0.19 en 0.30.
