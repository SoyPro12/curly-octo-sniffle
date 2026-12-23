# Keuring van parts.json v4, alleen met rekenwerk

Gekeurd op 23 dec 2026: `Tools/Blender/lv01/robotarm/parts.json`, versie v4, tegenover `review/parts-v3.json`. Alle getallen staan in de bouwruimte van het bestand (oorsprong in het schoudergewricht, +X langs de arm, Z de scharnieras van de elleboog, -Y de voorkant), in meter; marges in millimeter. Hoeken om de armas volgen `conventions.angles` (0 = +Z, 90 = +Y, 180 = -Z, 270 = -Y).

Hoe er gerekend is. Gewoon `python3` met `json`, `math` en `numpy`, zonder Blender. De botten komen uit `kaders.json` (de tabel `botten` in parts.json wijkt er hoogstens 0.05 mm van af). Buizen, stangen, klemmen en bussen zijn als cirkels en cilinders nagerekend. Voor de schouder zijn de delen van de romp als wiskundige vormen genomen (flens en kom als omwentelingslichaam om c, de tophaak als volle torus, de bussen als cilinders) en de delen van de bovenarm als punten op hun oppervlak; de bovenarm is gedraaid over 15 tot 60 graden om elke as loodrecht op de armas (om de 5 graden, rond het minimum om de graad) met een draai om de armas van min 60 tot plus 60 (om de 10 graden, rond het minimum om de 2). Voor de hand is elk kootje als punten om de 0.5 mm opgebouwd en met de botten in rust, open, greep, vuist en duim alleen gezet; een afstand uit dat raster kan tot ongeveer 0.3 mm te ruim zijn. De baan van een strook of kabel staat niet in het bestand: waar ik er een nodig had, staat erbij welke ik aannam.

Het bestand is tijdens de keuring gewijzigd, niet door mij: ik begon met de versie van 23:03 (61111 bytes) en om 23:31 stond er een nieuwe (62008 bytes, md5 `4e1b1cb518622326aa033612c7b6fabb`). Verschil tussen de twee: `tonghals` groter (x 0.2865 tot 0.312, y +-0.016, z +-0.0196), `bus_A_eind` weer een eigen item in 20_bovenarm (zelfde punt), `E_polsdraden` langer (0.076), en tekst bij `tandwiel_groot`, `polskegel.regel` en `bus_F_eind`. Dit verslag geldt voor de versie van 23:31: de drie gewijzigde maten zijn opnieuw nagerekend (bevinding 21 en 22, en de tabellen), de rest van de getallen is in beide versies gelijk.

De scripts staan buiten het project, in `/tmp/claude-0/-home-user/3c151d9c-96e1-5cb0-95c6-8cb12f867010/scratchpad/` (`c1.py`, `sh_static.py`, `swing.py`, `swing2.py`, `band.py`, `kooi.py`, `kooi2.py`, `kooi3.py`, `oa.py`, `hand.py`, `hand2.py`, `hand3.py`, `kab.py`). Niet gelezen: `review/blind/`, `review/keys/`, `briefs/`, `SCORE.md`, `BUILD-LOG.md`, `parts/*.py`, `previews/`. In het project is niets gewijzigd behalve dit verslag.

## Oordeel

Eén echte botsing, en ze zit in elk vingergewricht: de nieuwe ronde kraag loopt 1.4 mm in de lip van het volgende kootje (bevinding 1). Verder past de herstelplaat niet op het brugblok (2). De rest is krap of onduidelijk, niet stuk: de schouder blijft bij 60 graden zwaaien overal vrij (kleinste afstand 4.7 mm als de kooi haar hele zone vult, 12 mm met de stroken zoals ze beschreven staan), de buigkantregel houdt voor elk nieuw item, en de onderarm past.

Ernst: **fout** = bouwen volgens het getal geeft een botsing, een zwevend deel of iets dat niet past. **twijfel** = krap of onduidelijk. **tekst** = alleen de omschrijving klopt niet.

## Bevindingen

### Fout

**1. fout. `40_hand`: `kootjes.vorm`, `kootjes.duim`, `middenhandstangen.einde` en `beweging.vingers.regel`. De kraag zit in de lip van het volgende kootje.**
De schacht eindigt op lengte - 0.0080 en "dan" komt een ronde kraag r 0.0050 van 0.003 lang: van lengte - 0.0080 tot lengte - 0.0050. De lip van het volgende kootje is een schijf r 0.0064 om het gewricht op x = lengte en reikt dus terug tot lengte - 0.0064. Kraag en lip overlappen 1.4 mm over de hele dikte van de lip (|z| <= 0.0032, |y| tot 0.004). Bij de duim: schacht tot lengte - 0.0090, kraag r 0.0058 tot lengte - 0.0060, lip r 0.0072 tot lengte - 0.0072: 1.2 mm overlap. Dat zijn twee objecten op twee botten, en omdat de lip rond is om de scharnieras verandert het in geen enkele stand. Het raakt 12 gewrichten: de negen van wijs-, middel- en ringvinger (stang naar kootje 1, 1 naar 2, 2 naar 3), de pinkknokkel en de twee duimgewrichten tussen de kootjes. Bij de vier knokkels aan de middenhandstangen geldt het als "op het stangeinde" betekent: voorbij het einde, van 0.0080 tot 0.0050 voor de knokkel, zoals bij de kootjes. In v3 was dit vrij (schacht tot lengte - 0.0095, lip r 0.0080: 1.5 mm ertussen). De puntenwolken bevestigen het: kraag en lip op 0.0 mm in alle vijf de standen.
Voorstel, één van de twee:
- a. De kraag 0.0010 lang: van lengte - 0.0080 tot lengte - 0.0070 (duim: lengte - 0.0090 tot lengte - 0.0080). Dan 0.6 mm lucht tot de lip (duim 0.8), even veel als tussen lip en wang. De schacht blijft zoals ze is; ring_02_r houdt 7.1 mm.
- b. De kraag 0.003 lang laten en alles 2 mm terugzetten: schacht tot lengte - 0.0100, kraag van lengte - 0.0100 tot lengte - 0.0070 (duim: schacht tot lengte - 0.0108, kraag tot lengte - 0.0078). Dan houdt ring_02_r 5.1 mm schacht over (2.1 mm tussen de twee ringetjes), middle_02_r 7.2 en index_02_r 8.5.
Bij `middenhandstangen` hetzelfde getal kiezen en de zin eenduidig maken: "kraag om het stangeinde, van 0.0110 tot 0.0080 voor de knokkel" kan daar ook, want de stang (r 0.0036) is dunner dan de kraag. Pas `beweging.vingers.regel` mee aan. Met voorstel a nagerekend in alle standen: kraag tot lip 0.5 mm in het raster (0.6 gerekend), de rest ongewijzigd.

**2. fout (klein). `20_bovenarm` `vork.herstelplaat`: de plaat past niet op het achtervlak van het brugblok.**
Maat X 0.012 bij Z 0.030, 8 graden scheef: in X meet ze dan 0.012 x cos 8 + 0.030 x sin 8 = 16.1 mm, met de lasrups rondom 18.1 mm. Het achtervlak van het brugblok is in X 14.0 mm lang (0.226 tot 0.240). Minstens 2.1 mm van de plaat hangt dus buiten het blok: naar de elleboog in de open ruimte tussen de platen (|Z| < 0.0235 vanaf X 0.240, die volgens `vork.note` en de elleboogregel vrij blijft) of naar klem 1. Een botsing geeft het niet (de hoek ligt 0.043 van de pen, de onderarm blijft daar binnen 0.0363), maar de las hangt in de lucht.
Voorstel: `"maat": "X 0.010, Z 0.030", "scheef": 3` (11.6 mm, met las 13.6 mm), of 8 graden houden met X 0.008 bij Z 0.026 (11.5 mm, met las 13.5 mm).

### Twijfel

**3. twijfel. `20_bovenarm` `kooi.openingen` tegenover `stroken.breed`, de voethoeken en de maat van de lampplaat.**
"Halverwege minstens 0.016 open" haalt geen van de vier openingen als de stroken recht (langs een grote cirkel) van de voet naar de plaat lopen. Aan de voet is er 14.0, 17.7, 15.0 en 18.2 mm open (hart op asstraal 0.0395, min de halve breedtes). De drie middelste stroken (12 + 16 + 12 = 40 mm) komen samen op de lange rand van de plaat, die 40 mm is: daar is de opening 0, halverwege dus ongeveer 10 en 7 mm. De buitenste stroken (92 en 268) liggen, gezien vanaf de plaat, bijna achter die van 134 en 222: hun voeten staan maar 7.6 graden uit elkaar om de plaatas. Recht gelegd vallen 92 en 134 halverwege 3.5 mm over elkaar (naar het midden van de zijkant van de plaat) of houden ze 2 mm over (naar de verre hoek).
Voorstel: geef de stroken 92 en 268 een bocht via [0.001, +0.0555, -0.035] en [0.001, -0.0555, -0.035] (op r 0.0655; 66 en 68 graden van k, dus binnen de kap) naar de verre hoeken van de plaat. Dan zijn de buitenste openingen tussen een kwart en driekwart minstens 16 en 21 mm. Voor de twee binnenste is 16 mm met deze breedtes niet haalbaar; schrijf daar "halverwege minstens 0.008", of maak de stroken 134 en 222 smaller (0.009). Bijkomend: het tandwiel (doorsnee 24 mm) is breder dan elke opening en ligt met zijn hart ongeveer 7 mm van de hartlijn van strook 134. Je ziet het dus in twee openingen, half achter die strook. Dat mag, maar "tussen de stroken 134 en 180" is ruimer gezegd dan het is.

**4. twijfel. `20_bovenarm` `kooi.banden.op_graden_van_de_plaatas` 46: de dwarsband valt op de kraag.**
De voet van strook 180 ligt zelf op 46.7 graden van de plaatas. De band (10 mm breed, 41.7 tot 50.3 graden) ligt daar op X 0.048 tot 0.054 bij asstraal 0.045 tot 0.0375, en de kraag begint op X 0.050 met r 0.043: tussen ongeveer hoek 155 en 205 zit de band half in de kraag en over de voetlip van strook 180. Pas bij de stroken 134 en 222 komt ze los (X ongeveer 0.04, 16 mm boven de voet).
Voorstel: `"op_graden_van_de_plaatas": 36`. Dan ligt de band bij strook 180 op X 0.039 tot 0.047 (3 mm boven de kraag) en blijft haar binnenrand 6 graden (ongeveer 7 mm) van de plaathoek. Nagerekend in de zwaai: minstens 31 mm tot de romp.

**5. twijfel. `20_bovenarm` `dunne_stangen` en `klem_0`: "door een gat in de band" past niet met de stralen.**
De band van klem 0 is van r 0.0255 tot 0.0300, dus 4.5 mm dik. De stang (as op r 0.026, r 0.003) beslaat r 0.0230 tot 0.0290. Ze is 6 mm dik en steekt 2.5 mm binnen de band uit: het "gat" is een open gleuf aan de binnenkant, met 1.0 mm band erbuiten.
Voorstel: schrijf het zo ("de dunne stangen liggen in twee uitsparingen aan de binnenkant van de band, elk met een opgelast beugeltje"), of maak de band daar plaatselijk dikker (een uitgeklopte bult tot r 0.0315 bij hoek 250 en 290, buiten de voorkantregel want klem 0 ligt 0.16 van de elleboog).

**6. twijfel (klein). `20_bovenarm` `dunne_stangen.as_op[].r` 0.026 tegenover de wand van `klem_1`.**
De as van elke stang ligt 33.63 mm van het ringmidden [0.008, 0]; de stang beslaat 30.63 tot 36.63 mm en de wand loopt van 29.0 tot 36.0. Ze steekt 0.63 mm buiten de buitenrand van de klem (voorste punt Y -0.0274 waar de klem daar tot Y -0.0269 komt). Ze landt dus wel, maar hangt over de rand. In v3 (r 0.0225) hing ze 1.9 mm over de binnenrand.
Voorstel: `"r": 0.0253` voor beide. Dan 35.93 mm (0.07 binnen de rand), en de lucht blijft: stang tot huls A 2.8 mm, spanner tot buis A 2.6 mm, spanner tot de wartel van C 2.5 mm, tot de kraagbout op 247.5 en 292.5 graden 3.3 mm.

**7. twijfel. `20_bovenarm` `buis_A.huls` en `buis_B.messing_huls`: 0.9 mm tot de buurbuis.**
Hartafstand A tot B is 23.69 mm. Huls A (r 0.0138, X 0.072 tot 0.094) tot buis B (r 0.009): 0.89 mm. Messing huls B (r 0.0108, X 0.132 tot 0.160) tot buis A (r 0.012): 0.89 mm. Dat is onder `tolerance` 0.002, en de "randen: 2" van huls A zijn er nog niet bij geteld: een rand van 1 mm raakt buis B.
Voorstel: `buis_B.as_yz` [0.0125, 0.0062]. Dan huls A tot B 2.1 mm en huls B tot A 2.1 mm, A tot B 3.9, B tot C 6.3, huls B tot de wartel 3.0, B tot de band van klem 0 2.6, in het brugblok 0.5 mm van het achtervlak (als nu) en vrij in klem 1. De teksten gaan dan mee: `buis_B.note` "3.9 mm lucht tot buis A, 6.3 mm tot buis C", `klem_0.zadels` "0.7 tot 2.6 mm".

**8. twijfel. `30_onderarm` `hoofdbuis` tegenover `polsklem_A`: de dunnere draagbuis raakt de klem niet meer.**
De buis is nu r 0.0095 en eindigt op X 0.478 "in polsklem A", maar de boring van polsklem A is r 0.012: rondom 2.5 mm spleet. In v3 (r 0.014) dekte de buis de boring af. Ze raakt nu alleen de kopse kant van de polsas (r 0.011, vanaf X 0.478). Zwevend is ze niet, maar je kijkt langs de buis in de klem.
Voorstel: een eindkraag op de buis, bijvoorbeeld `"eindkraag": {"x": [0.472, 0.476], "r": 0.0125}` (dekt de boring; 1.4 mm van de zijstangen, 2.0 mm van de dunne stangen 215 en 325).

**9. twijfel. `40_hand` `middenhandstangen.van_naar` tegenover `handblok.note`: de stangen bereiken de dwarsplaat niet.**
Volgens `handblok` vertrekken de vier stangen uit de dwarsplaat (x_seg 0.022 tot 0.026) en is de band daarvoor hol. Volgens `middenhandstangen` beginnen ze in de oorsprong van het middenhandbot, op x_seg 0.0344, 0.0338, 0.0337 en 0.0331: 8.4, 7.8, 7.7 en 7.1 mm voor de plaat, in het holle deel. In v3 zat daar het massieve blok. Opzij raken drie stangen de wand van de band (wijsvinger 1.4, middelvinger 2.1, pink 1.5 mm in de wand); de ringvingerstang raakt haar precies niet (0.0 mm).
Voorstel: "de stang begint op het voorvlak van de dwarsplaat (x_seg 0.026), op de lijn van het middenhandbot terug verlengd, en loopt vandaar door de oorsprong naar de knokkel". De assen komen dan op de plaat uit op (y_seg, z_seg) = (-0.0038, 0.0231), (-0.0072, 0.0018), (-0.0052, -0.0093) en (-0.0042, -0.0215), alle binnen de doos.

**10. twijfel (klein). `30_onderarm` `dunne_stangen` 215 en 325, `as_r_van_tot` [0.0215, 0.0175], tegenover de wand van `klem_2`.**
Op X 0.363 ligt hun as 26.90 mm van het ringmidden; de stang beslaat 23.90 tot 29.90 en de wand begint op 24.5: 0.6 mm hangt boven de boring. De stang op 270 (28.0 mm, 25.0 tot 31.0) staat helemaal op de wand.
Voorstel: `"as_r_van_tot": [0.0222, 0.0175]` voor 215 en 325 (24.58 tot 30.58). Bij klem 3 lopen ze dan 3.7 mm binnen de band.

**11. twijfel. `20_bovenarm` `naafschijf.tanden.r_tand` 0.028 tegenover de envelope.**
De pen staat op X 0.2777; de tandtoppen komen tot X 0.3057 en de envelope van 20_bovenarm stopt op 0.305 (v3: schijf r 0.026 tot 0.3037). `kit.report` zal dat melden. Het raakt niets: de onderarm blijft binnen 0.055 van de elleboog tussen Z -0.0215 en +0.0215, en klem 2 blijft 0.0553 van de pen.
Voorstel: envelope `max` X 0.306, of `r_tand` 0.027.

**12. twijfel (klein). `30_onderarm` `polsklem_A.bus_F_eind` en `zijstangen.messing_huls.x_op_135`, met `50_kabels` F.**
Bus F_eind (r 0.004 op r 0.030, hoek 120) beslaat r 0.026 tot 0.034 en steekt 1.0 mm buiten de klem (r 0.033), net als de busjes D in v3; de versie van 23:31 zegt dat nu zelf. Ze staat 2.8 mm van zijstang 135. De messing huls op die stang (r 0.008) eindigt op X 0.458, 10 mm voor de busmond (X 0.468): loopt kabel F die 10 mm recht in de bus, dan passeert hij de huls op 0.9 mm; met een vloeiende boog vanaf het laatste via-punt 2.0 mm.
Voorstel: bus F_eind op hoek 115, r 0.029: [0.476, 0.0263, -0.0123]. Dan valt ze binnen de klem (0.025 tot 0.033), 3.1 mm van de zijstang en 2.6 mm van de uitsparing op 90. `50_kabels` F `naar` en `interfaces.kabelbussen` gaan mee. Of de huls 6 mm naar de elleboog: `x_op_135` [0.434, 0.452] (5.7 mm van de band van klem 3).

**13. twijfel (klein). `20_bovenarm` `kooi.stroken`: `dik` 0.005 in een schil van 0.062 tot 0.069, en het einde onder de lampplaat.**
Het binnenvlak van de plaat is vlak en ligt 0.066 van het gewricht. Op 4 mm binnen haar rand is dat r 0.0693 (lange zijde) en 0.0679 (zijkant). Een strook van 5 mm op de bodem van de schil heeft haar buitenvlak op r 0.067: daar blijft 2.3 en 0.9 mm lucht tot de plaat. Alleen als het strookeinde tot r 0.069 opkomt, raakt het (0.3 mm lucht op de lange zijde, 1.1 mm in de plaat aan de zijkant).
Voorstel: zet erbij "het strookeinde ligt met zijn buitenvlak op r 0.069 tegen het binnenvlak van de plaat" of geef een vulplaatje van 2 mm onder de klinknagel.

**14. twijfel (klein). `20_bovenarm` `kooi.stroken`, voet van strook 92, naast `bus_B_eind`.**
De voet van strook 92 (18 mm breed) beslaat op de rand van de kraag hoek 80 tot 104; bus_B_eind staat op het cilindervlak op hoek 110 en beslaat 104.7 tot 115.3, op X 0.052 tot 0.060, 2 mm onder het bovenvlak. De "omgezette lip" van die voet kan dus niet over de rand van de kraag vallen zonder de bus te raken. In v3 stonden de voeten op asstraal 0.020 tot 0.033, ver van de rand.
Voorstel: "de lip ligt op het bovenvlak, niet over de rand", of strook 92 op hoek 90 (1.5 mm meer).

### Tekst

**15. tekst. `klem_1.note`: "de stang van buis C ligt tegen de boring".**
Buis C is ter hoogte van klem 1 al de dunne stang (r 0.0048 vanaf X 0.152). Haar buitenste punt ligt 27.1 mm van het ringmidden, de boring is r 0.029: 1.9 mm lucht. (Buis A klopt: 29.33 mm, 0.33 mm in de wand.) Voorstel: "de stang van buis C staat 1.9 mm vrij en wordt, net als buis B, door de zadelplaat gehouden", of een klemblokje van 2 mm erbij.

**16. tekst. `50_kabels` A `grootste_r_van_het_gewricht` 0.108.**
Het nieuwe eindpunt [0.106, 0, -0.030] ligt zelf al op 0.1102 van het gewricht, de busmond (Z -0.038) op 0.1126, en een kabel die langs -Z de bus in komt reikt nog verder (0.113 tot 0.118, naargelang de boog). Voorstel: 0.118, of "meldt de bouwer".

**17. tekst. `beweging.schouder.regel`: "binnen 50 graden van c" en "geschat blijft daar 15 mm".**
De ring van de tophaak (als volle torus gerekend) komt tot 50.3 graden van c, op r 0.101. Voorstel: 51 graden. En de schatting: de rand van de kooizone (r 0.071 op 72 graden van k) komt bij de tophaak tot 12.2 mm, niet 15. Het krapste punt van de zone ligt bovendien niet bij de tophaak maar bij de boutkoppen van de flens (4.7 mm) en bij bus_H (7.9 mm); zie de tabel onderaan.

**18. tekst. `stations.polsklem_b_onder` 0.532.**
`polsklem_B` loopt sinds v3 van X 0.512 tot 0.522; 0.532 is het einde van de polskegel. Voorstel: 0.522, en eventueel `polskegel_onder` 0.532. (Overgebleven uit v3, geen wijziging van v4.) De andere stations kloppen met de items, ook de nieuwe (`kraag_onder` 0.066, `klem0_*` 0.100 en 0.112, `klem3_*` 0.415 en 0.427; die twee klemmen staan scheef en beslaan in werkelijkheid X 0.097 tot 0.115 en 0.412 tot 0.431).

**19. tekst. `duimsteun.note` "pen r 0.0022" tegenover `kootjes.duim` "pen r 0.0025".**
Het eerste duimgewricht krijgt zo een dunnere pen dan de twee volgende. Kies er één.

**20. tekst. `version` en kleine omschrijvingen.**
- "Niet gewijzigd: alle gewrichten, de vork (...), klem 1 en klem 2, de pols van polsklem A": v4 voegt daar wel dingen aan toe: de herstelplaat op de vork, tanden (r 0.028) en een grote bout op de naafschijf, de zadelplaat in klem 1, bus F op klem 2, bus F_eind op polsklem A. Schrijf "hoofdmaten niet gewijzigd".
- De datum in `version` is 24 dec 2026; het bestand is van 23 dec.
- `kooi.note`: de voeten liggen op r 0.0616 tot 0.0659 van het gewricht, niet "0.062 tot 0.066": de binnenhoek van de voet ligt 0.4 mm onder de schil van de kooi (in de lege millimeter tussen mechaniek en kooi; het raakt niets).
- `10_schouderbasis` `kogel`: "ruwheid minstens 0.5", maar er staat geen materiaalsleutel bij en `staal_grijs` heeft rough 0.42. Noem de sleutel (`roest_zwaar` 0.80 of `roest_staal` 0.62).
- `30_onderarm.material`: "de dunne stang" (er zijn er nu drie).
- `naafschijf.grote_bout`: de kop (r 0.0035 op r 0.019) beslaat r 0.0155 tot 0.0225 en ligt dus over de ringen op 0.016 en 0.022. Voor een "te grote bout" kan dat de bedoeling zijn.

**21. tekst. `beweging.elleboog.regel`: "de onderarm blijft daar binnen 0.0363 van de pen" tegenover de nieuwe `tonghals`.**
De tonghals is in de versie van 23:31 op de gebouwde maat gezet: x 0.2865 tot 0.312, y +-0.016. Zijn hoeken (X 0.312, Y +-0.016) liggen 0.0378 van de pen, niet meer binnen 0.0363 (dat getal hoorde bij y +-0.012). Het brugblok begint op 0.0377 van de pen. Een botsing is het niet: over de hele buiging van 0 tot 125 graden blijft de tonghals minstens 5.5 mm van het brugblok (het kleinst bij 125 graden), en in Z houdt hij 3.9 mm tot de vorkplaten. De buigkantregel haalt hij op X 0.312 met 1.8 mm (v3: 5.8). Voorstel: in de regel "binnen 0.0378 van de pen", en erbij dat dit met 125 graden buiging 5.5 mm van het brugblok blijft.

**22. tekst (klein). `50_kabels` E: `lengte` 0.076 tegenover "de vrije lengte tussen de busmonden is minstens 0.071".**
De draad eindigt 0.003 in elke bus, dus vrij is er 0.076 - 0.006 = 0.070 (de note rekent zelf zo: 0.068 gaf 0.0624). Dat is 1 mm minder dan de zin belooft. Genoeg is het wel: nagerekend komen de busmonden bij 55 graden kantelen met rol 60 tot 0.0660 (hoek 270) en 0.0658 (hoek 134) uit elkaar, in rust 0.048. Voorstel: "minstens 0.070", of lengte 0.077.

## Nagerekend en in orde

### 1. Bovenarm: de bundel

| Wat | Getal |
|---|---|
| Buis A tot B, A tot C, B tot C (lucht) | 2.69, 7.79, 6.98 mm (de notes zeggen 2.7, 7.8 en 7) |
| Na de stap van C (r 0.0048): A tot C, B tot C | 10.5, 9.7 mm |
| Huls A tot buis C; messing huls B tot buis C (voor de stap) en tot de wartel | 6.0; 5.2 en 3.7 mm |
| Wartel C tot buis A | 6.3 mm |
| In het brugblok (Y -0.0165 tot 0.022, Z +-0.0315) | A: 0.0 mm voor (gelijk met het blok, zoals de note zegt), 14.5 achter, 7.5 buiten. B: 0.5 mm achter, 20 voor. C als stang: 3.2 mm voor, 11.7 binnen |
| In de boring van klem 1 (r 0.029 om [0.008, 0]) | A 0.33 mm in de wand (note: 0.3), B 13.6 mm vrij, stang C 1.9 mm vrij (zie 15) |
| In de band van klem 0 (r 0.0255) | A 0.68, C 0.76, B 3.21 mm (note: 0.7 tot 3) |
| Dunne stang 250 tot buis A; spanner tot buis A; stang tot huls A | 5.2; 3.2; 3.4 mm |
| Dunne stang 290 tot buis C; spanner tot buis C en tot de wartel | 6.6; 4.6 en 3.1 mm |
| Dunne stangen onderling; spanners onderling | 11.8; 7.8 mm (de spanners overlappen in X niet) |
| Dunne stangen op het ondervlak van de kraag | buitenkant op asstraal 0.029, kraag tot 0.043; 2.6 mm van de kraagbouten op 247.5 en 292.5 graden; 5.2 mm van het gat van buis A |
| Buizen in de kraag | steken 0.006 in (X 0.060 tot 0.066); buitenste punt op 24.8 mm, binnenrand van de boutkoppen op 31.5 mm |
| Klem 0 scheef, 6 graden | 0.030 x sin 6 = 3.1 mm (note: 3). Band X 0.0969 (achter boven) tot 0.1151 (voor onder), oor tot X 0.0964 |
| Klem 0 tot huls A (einde X 0.094) | 5.1 mm |
| Klem 0 tot de spanner op 250 (begin X 0.128) | 13.0 mm; tot messing huls B en de wartel meer dan 17 mm |
| Bus A_eind op klem 0 | op r 0.030, hoek 180, op de draaias van de scheefstand: blijft staan. Bus 10 mm op een band van 12 mm; 11 mm van de klinknagel op 215 |

### 2. Buigkantregel (toegestaan 0.52 x afstand tot X 0.2777)

| Item | X | voor (-Y) | toegestaan | marge |
|---|---|---|---|---|
| Buis A, einde | 0.236 | 0.0165 | 0.0217 | 5.2 mm |
| Stang van buis C, einde | 0.236 | 0.0133 | 0.0217 | 8.4 mm |
| Brugblok, einde | 0.240 | 0.0165 | 0.0196 | 3.1 mm |
| Klem 1 (ongewijzigd) | 0.222 | 0.0280 | 0.0290 | 1.0 mm |
| Dunne stang, einde op klem 1 (krom: +2 mm) | 0.196 | 0.0274 | 0.0425 | 15.1 (13.1) mm |
| Spanner op 290 | 0.170 | 0.0294 | 0.0560 | 26.6 mm |
| Wartel C; klem 0 scheef; huls A | 0.156; 0.115; 0.094 | 0.0175; 0.0315; 0.0183 | | 46; 53; 77 mm |
| Draagbuis onderarm, begin | 0.310 | 0.0095 | 0.0168 | 7.3 mm (v3: 2.8) |
| Klem 2 (ongewijzigd) | 0.333 | 0.0280 | 0.0288 | 0.8 mm |
| Dunne stang 270; 215 en 325 | 0.363 | 0.0230; 0.0153 | 0.0444 | 21; 29 mm |
| Klem 3 scheef (voorkant naar de elleboog) | 0.412 | 0.0320 | 0.0700 | 38 mm |
| Draad D200, los | 0.420 | 0.0170 | 0.0740 | 57 mm |

Binnen 0.055 van de elleboog staat van v4 alleen het einde van de drie buizen (tot X 0.236), de herstelplaat (zie 2) en de tanden en bout van de naafschijf (Z -0.047 tot -0.040, buiten de vorkplaten). Kabel F zit achter (+Y) en beweegt bij het buigen van de bovenarm weg. De tonghals (nu Y -0.016 vanaf X 0.2865) voldoet bij zijn begin letterlijk niet aan de regel (toegestaan 0.0046), net als in v3; hij hoort bij de tong tussen de vorkplaten en blijft bij 125 graden 5.5 mm van het brugblok (zie 21).

### 3. Schouder

Zones in rust:

| Deel | Gerekend | Regel |
|---|---|---|
| Kooi, voet van de stroken | r 0.0616 tot 0.0659, 46 tot 63.5 graden van k | schil 0.062 tot 0.071, binnen 72 |
| Kooi, stroken recht gelegd | tot 61 graden van k | binnen 72 |
| Lampplaat | midden op r 0.07097, 38.8 graden van k; r 0.066 tot 0.0769 (met klinknagels 0.0783, scherpe hoek 0.0779); tot 60.5 graden van k (scherpe hoek 61.2) | tot r 0.079, binnen 62 |
| Lamp | r 0.0736 tot 0.0742 | tot 0.0745 |
| Tandwiel | r 0.055 tot 0.0602, tot 39.5 graden van k, hoek om X 149; 10 mm onder de kraag, 12 mm onder de plaat, 20 mm van de kogelpan | schil 0.053 tot 0.061, binnen 55 |
| Beugel | voet r 0.0555 tot 0.0605, 23 graden van k; midden van de strip r 0.0555 (met de dikte 0.054) | idem |
| Kraag met klinknagels, bus_B_eind | 41.7 en 44.4 graden van +X | binnen 45 |
| Romp: flens, kom, bussen SA/N1/N2, bus H | 29.1, 28.5, 35.5, 39.3 graden van c, alles op r >= 0.072 | buiten 0.072, binnen 50 |
| Romp: tophaak | r 0.0827 tot 0.1227, tot 50.3 graden van c (zie 17) | idem |
| Romp: tandwielen | r tot 0.0484 en 0.0497, 32 en 20 graden van c | binnen 0.050, binnen 36 |

De zones van romp en bovenarm overlappen in rust nergens: de kleinste afstand van kooi of lampplaat tot een rompdeel is 81 mm.

Kleinste afstand na zwaaien (mm). "Naar hoek" is de kant waarheen de arm zwaait, in de hoeken van het bestand; "draai" is om de armas, rechtsom positief. Voor kooi en lampplaat liggen alle minima op 60 graden zwaai en 60 graden draai (de zone tot bus_N2 op 56); voor de kraagrand op 60 graden zwaai met draai 0 tot -30.

| Bovenarm | flens | boutkoppen flens | kom | tophaak | SA | N1 | N2 | H |
|---|---|---|---|---|---|---|---|---|
| Kooizone vol (r 0.071, 72 graden van k) | 7.7 | 4.7 | 15.7 | 12.2 | 10.5 | 10.8 | 10.5 | 7.9 |
| Lampplaatzone vol (r 0.079, 62 graden) | 9.3 | 11.0 | 15.8 | 14.4 | 10.9 | 13.0 | 7.2 | 4.2 |
| Stroken zoals beschreven (recht, r 0.071) | 15.7 | 14.5 | 23.5 | 39.3 | 33.5 | 35.2 | 30.6 | 12.3 |
| Dwarsband (46 graden, tussen de buitenste stroken) | 33 | 33 | 40 | 60 | 48 | 50 | 36 | 50 |
| Lampplaat met klinknagels | 20.2 | 20.1 | 26.7 | 19.6 | 18.8 | 18.6 | 16.5 | 61.2 |
| Lamp | 40.7 | 41.1 | 46.6 | 35.9 | 38.4 | 37.9 | 36.7 | 81.5 |
| Kraagrand met klinknagels (r 0.0445) | 13.5 | 11.9 | 20.7 | 83 | 67 | 70 | 56 | 12.9 |

- Kleinste van alles, als de kooi haar zone tot de rand vult: 4.7 mm, rand van de kooi (72 graden van k, r 0.071, punt [-0.006, -0.060, -0.038]) tot de boutkoppen van de flens, bij 60 graden zwaai naar hoek 264 (voor) met draai -60. De boutkoppen zijn als ring gerekend, omdat hun hoeken niet in het bestand staan.
- Kleinste met de delen zoals ze beschreven staan: 11.9 mm, kraagrand tot de boutkoppen (zwaai naar hoek 0, de romp, draai -20), en 12.3 mm, voet van strook 92 tot bus_H (zwaai naar hoek 7, draai +60). Voor de lampplaat: 16.5 mm tot bus_N2 (zwaai naar hoek 224, draai -60), 19.6 mm tot de tophaak (hoek 248, draai -60).
- De standen met de kleinste marge (60 graden naar de romp of 60 graden naar voren, telkens samen met 60 graden draai) staan zo niet in `getoetst_op`: hangend is daar 30 graden, en de draai om X staat er als een losse stand.
- Binnenin: het kooimechaniek (r >= 0.054) blijft in elke stand 4.3 mm buiten de tandwieltoppen van de romp (r 0.0497) en na 60 graden zwaai meer dan 60 graden van de steel. De kooi blijft 35 graden (36 mm) van de steel.

### 4. Onderarm

| Wat | Getal |
|---|---|
| Zijstang: as r 0.0235 (X 0.333) naar 0.0190 (X 0.490), 1.64 graden helling | |
| Draagbuis tot zijstang | 8.5 mm op X 0.333, 4.3 mm op X 0.478 |
| Draagbuis tot de messing hulzen | huls 45 tegenover de mof (X 0.384 tot 0.390): 2.4 mm; huls 135 (X 0.440 tot 0.458) tot de buis: 2.4 mm |
| Draagbuis tot dunne stang 270; 215 en 325 | 7.5 mm (bij de mof 5.5); 5.0 mm aan het eind |
| Stangen onderling, kleinste | zijstang 135 tot dunne 215: 13.5 mm; dunne 270 tot 215 of 325: 11.5 mm |
| Zijstangen in de boring van klem 2 (r 0.0245) | 0.28 mm van de wand op X 0.333 (note: 0.3), 1.10 mm op X 0.363 |
| Zijstangen tegen klem 3 (binnen r 0.0265) | buitenkant op r 0.02665, 0.02648 en 0.02631 op X 0.415, 0.421 en 0.427: van 0.15 mm in de band tot 0.19 mm vrij (note: 0.0210 + 0.0055 = 0.0265) |
| Dunne stangen bij klem 3 | 270: 3.5 mm binnen de band; 215 en 325: 3.8 tot 4.3 mm (note: 4); de kromme 325 houdt 1.8 mm |
| Zijstangen in polsklem A | beslaan r 0.0139 tot 0.0249 op X 0.476 en 0.0135 tot 0.0245 op X 0.490; uitsparingen op r 0.025 tot 0.029 bij 0, 90, 180, 270 (+-12): vrij. 1.5 mm van de boring |
| Dunne stangen op polsklem A | 270: r 0.017 tot 0.023, 2 mm binnen de uitsparing op 270; 215 en 325: r 0.0145 tot 0.0205 |
| Bus F op klem 2 | [0.363, 0.0348, -0.0155] = hoek 120, r 0.031 om het ringmidden: klopt. Staat op de wand (27 tot 35 mm van 24.5 tot 36). Tot de lip 5.5 mm in Z (tot de boutkop 2.5), tot zijstang 135 9.3 mm, tot busje D200 35 mm |
| Bus F_eind op polsklem A | [0.476, 0.0260, -0.0150] = hoek 120, r 0.030: klopt. Hoek 112.3 tot 127.7, uitsparingen tot 102 en vanaf 168; tot busje D 32 mm (zie 12 voor de rand en de zijstang) |
| Busjes D tot de dunne stangen 215 en 325 | 10.8 mm |
| Klem 3 scheef, 5 graden | 0.0305 x sin 5 = 2.7 mm (klopt). Band X 0.4124 (voor) tot 0.4296 (achter), oor (Y 0.040) X 0.4185 tot 0.4305 |
| Klem 3 tot de hulzen en de mof | huls 45 eindigt X 0.390, huls 135 begint X 0.440, band bij de zijstangen X 0.4163 tot 0.4283: 26 en 11.7 mm; de mof (tot X 0.400) zit binnen de band |
| Klem 3 tot kabel F en de draden | F op r 0.070 of meer boven de band (35 mm), oor tot F 30 mm; D340 loopt 5.5 mm boven de band, voor zijn klemmetje |
| Envelope 30 | klem 3 r 0.032 met klinknagels, oor Y 0.040, bus F Y 0.039: binnen |

### 5. Hand

| Wat | Getal |
|---|---|
| Schacht per kootje (0.0075 tot lengte - 0.0080) | index_01 25.3, index_02 10.5, middle_01 36.2, middle_02 9.2, ring_01 34.3, ring_02 7.1 mm (note: 7). Zonder de twee ringetjes 3 mm minder |
| Duim (0.0085 tot lengte - 0.0090) | thumb_01 26.3, thumb_02 13.4 mm |
| Topkootjes, schacht tot de bol | index 12.1, middle 11.8, ring 12.3, duim 16.8 mm |
| Hals tussen de wangen | hals 6.4 mm in 7.6 mm: 0.6 mm per kant; lip ook 0.6 mm per kant. Duim: 7.2 in 8.4, 0.6 per kant |
| Wang tot schacht of ringetje van het volgende kootje | 0.7 mm in elke stand (begin schacht 0.0075, wang r 0.0068; duim 0.0085 en 0.0078) |
| Vuist: totale hoek met de rusthoek erbij | wijsvinger 83/95/68, middelvinger 92/101/65, ringvinger 89/99/64 graden |
| Vuist, kraag tegen ringetje of schacht van de buur | krapst bij middle_02 op 101 graden: 1.5 mm tussen zijn ringetje en de kraag van middle_01. Niets klapt dicht |
| Vuist, tussen de vingers | middle_02 tot ring_02 2.5 mm en index_02 tot middle_02 2.6 mm, wang tot wang, met de schroefkop als volle schijf gerekend (zonder ongeveer 1 mm meer). Wangen zijn kleiner dan in v3 (r 0.0068 tegen 0.0085, z tot 0.0064 tegen 0.0070) |
| Greep, open, rust, duim alleen | tussen delen die geen gewricht delen minstens 3.6 mm (greep); duim tot handring 4.7 mm in elke stand |
| Duimsteun | wangen r 0.0078 op z 0.0042 tot 0.0072 tegen v3 r 0.0095 op z 0.005 tot 0.009: kleiner; strip 0.010 x 0.005 ongewijzigd |
| Handring | zelfde doos als v3 (x_seg 0.022 tot 0.036, y_seg -0.013 tot 0.006, z_seg +-0.030); halfronde einden r 0.0095 = de halve hoogte. Busjes E: [0.5728, -0.0190, 0.0000] en [0.5721, 0.0143, -0.0136] kloppen met het handsegment; dichtste punt 0.0235 van het polsgewricht (regel: buiten 0.022) |
| "Tonnetje van 13 mm breed en 13.6 mm dik" | 12.8 en 13.6 mm |
| De duim "scheelt 4 graden" | thumb_01 tot thumb_02: 4.0 graden; ringvingerknokkel 6.4, pinkknokkel 10.5 (de wangen staan daar om de as van het kootje, zoals het item zegt) |

### 6. Kabels

| Wat | Getal |
|---|---|
| A `van` | gelijk aan `bus_SA.op` |
| A `naar` | [0.106, 0, -0.030] = item `bus_A_eind` (20_bovenarm) = `klem_0.bus_A_eind` = `interfaces` |
| A buiten r 0.085 | via-punten op r 0.097, 0.100, 0.100, 0.100; busvoet SA op 0.0859. Vloeiend en radiaal uit de bus: nergens onder 0.0859. Rechte koorden zakken tussen SA en het eerste via-punt tot 0.0826: de kabel moet eerst recht de bus uit, zoals `baan` zegt |
| A tot de lampplaat | hart 25 tot 27 mm, kabelrand 21.5 mm; boven de kooikap nergens onder r 0.094 |
| A bij het eind | 16 mm van huls A; komt op de buitenkant (hoek 180), het oor van klem 0 zit op 60 |
| B, C, E | `van` en `naar` ongewijzigd en gelijk aan de bussen; E is langer gemaakt (zie 22) |
| D | busjes op klem 2 [0.363, -0.0036, +-0.0319]; D340 op r 0.038 blijft onder "hoogstens 0.040"; D200 op r 0.058 hangt 76 mm van kabel F |
| F `van` en `naar` | gelijk aan `bus_F` en `bus_F_eind` |
| F verste punt | r 0.075 in het middelste via-punt (klopt met `verste_r_van_de_armas`) |
| F tot de lip van klem 2 | begint op het ondervlak (X 0.363) en loopt naar +X, de lip stopt daar; 3.5 mm van de boutkop in Z |
| F tot klem 3 | 35 mm boven de band, 30 mm van het oor |
| Envelope 50 | A tot Z -0.084 en X 0.108, F tot Y 0.060 en Z -0.045: binnen |

### 7. Envelopes, stations en teksten

- 10_schouderbasis: ongewijzigd; kom tot Y +-0.059 (envelope 0.060), tophaak tot X -0.122 (envelope -0.13).
- 20_bovenarm: kooi tot X -0.034 en r 0.071; lampplaat tot Z -0.0744 en 0.077 van de armas (r_max 0.08); bus A_eind tot Z -0.038; grote bout tot Z -0.047; herstelplaat tot Y 0.025. Alleen de tanden van de naafschijf vallen erbuiten (11).
- 30_onderarm en 40_hand: alles binnen. `bounds` omvat alle envelopes.
- `stations`: kloppen, op `polsklem_b_onder` na (18).
- `conventions.symmetry`: buis A buiten-voor (Y -0.0045, Z -0.012), B achter en iets binnen, C voor-binnen; dunne stangen 250 en 290; onderarm 45 en 135, 215, 270 en 325; lippen op 90, oor van klem 0 op 60, lampplaat op 180: komt overeen met de items. Klem 0 en klem 3 draaien tegengesteld (bij klem 0 gaat de voorkant naar +X, bij klem 3 naar -X).
- `interfaces.schoudergewricht` en `interfaces.kabelbussen`: komen overeen met de items (kogelpan, schillen, A_eind, F, F_eind, buslengtes).
- Aantallen: stroken 5 met 5 breedtes en 5 hoeken, klinknagels klem 0 4 en klem 3 3, dunne stangen 2 en 3, kootjes 12: kloppen.
- `c`, `kapas_k`, `kooi.kap.as_k` en de richting van de steel zijn dezelfde as; `lampplaat.richting` en het tandwiel hebben lengte 1.
