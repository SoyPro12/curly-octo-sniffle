# Opdracht v6b: 30_onderarm

Bestand: `parts/30_onderarm.py`. Beelden: de onderste helft van `views/sheet_arm_zij.png` en `views/sheet_arm_voor.png`, de pols in `views/sheet_hand.png`; de onze in `previews/keur/ronde4/`.

Wat beide juryleden zagen: "de onderarm is een kluwen van draadjes en buisjes van bijna dezelfde dikte", "de klemmen zijn kleine rechthoekige plaatjes die op afstand wegvallen, zodat de hele arm leest als ruis rond een stok", "bij de pols versmalt de arm tot één punt waar de hand aan bengelt". Wat de sheet heeft: "drie brede klemringen met bouten die de hele bundel zichtbaar samenknijpen; op afstand drie donkere banden", "rustige stukken buis ertussen".

Drie ingrepen (maten in `parts.json`, noten met "v6b"):
1. **Band 2 en band 3 staan van de bundel**: 6 dik en 5 van de bundel, zodat ze rondom 9 tot 11 mm buiten de buizen staan. Brede, rustige, donkere vlakken (gesmeed, bijna zwart, blank op de randen), met weinig en grote bouten (kop r 0.0045): vijf op band 2, drie op band 3, plus de spanbouten. Haal de kleine gaten, happen en klinknageltjes weg die het vlak breken. Band 2 mag aan de voorkant en naar de elleboog hoogstens 3 mm groeien (8.5 mm tot band 1 bij 125 graden; band 1 groeit tegelijk); de buigkantregel blijft gelden. De bussen op de banden verhuizen mee (meld de nieuwe punten).
2. **Rust tussen de banden.** Tussen band 2 en band 3, en tussen band 3 en polsring A, zie je drie buizen (na band 3: één buis en twee stangen) en hoogstens twee dingen erlangs. Haal de rest weg of leg het tegen een buis: de kromme stang mag blijven, de herstelklem mag blijven, twee leidingen van r 0.004 boven de pols met elk hoogstens één bus. Geen knelblokken, losse koppelingen, ijzerdraad en extra busjes meer in het silhouet.
3. **De pols vullen.** De polskom zo groot als de pols toelaat (doel r 0.019, was 0.0155) en de dwarsplaat van polsring A dicht tot aan de kom, zodat de arm tussen de twee ringen niet insnoert tot een nek. `DOEL=55 python3 tools/bl.py --log logs/v6b_onderarm/pols.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` moet PASS blijven; haalt r 0.019 het niet, neem de grootste straal die het haalt en meld het getal.

Blijft: tong, tonghals, de drie buizen en hun loop, polsring A zelf (maten en plaats), de bussen.

Toets: `POSES=bouw,elleboog_90,elleboog_125 python3 tools/bl.py --log logs/v6b_onderarm/pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 20,30 --views none` en het polsraster (zonder `POSES`, `--parts 30,40`).

Meld ook: de breedte van band 2 en band 3 naast de bundel vlak ernaast (zij en voor), de marge bij de elleboog op 125 graden, de straal van de polskom en de hoek tot waar de pols schoon blijft.
