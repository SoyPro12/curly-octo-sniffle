# Keuring van parts.json v2, alleen met rekenwerk

Gekeurd op 23 dec 2026: `Tools/Blender/lv01/robotarm/parts.json`, versie v2. Alle getallen staan in de bouwruimte van het bestand (oorsprong in het schoudergewricht, +X langs de arm, Z de scharnieras van de elleboog, -Y de voorkant) in meter, marges in millimeter.

Hoe er gerekend is. De botten komen uit `kaders.json`, de standen uit het blok `beweging` en uit `tools/pose_check.py`, met dezelfde volgorde van draaien. Elk item is nagebouwd als wiskundige vorm (cilinder, ring, doos, bol, capsule, torus, kegel) met punten op het oppervlak om de 0.4 tot 1 mm. Een afstand is de kleinste afstand van de punten van het ene deel tot de vorm van het andere, en omgekeerd. Door dat raster kan een gemeten afstand tot ongeveer een halve rasterstap te ruim zijn. Blender is niet gestart. De scripts staan buiten de projectmap, in `/tmp/claude-0/-home-user/3c151d9c-96e1-5cb0-95c6-8cb12f867010/scratchpad/inspecteur2/` (`common.py`, `s1_consistent.py` tot en met `s13_pols_fix.py`). In het project is niets gewijzigd behalve dit verslag. De andere bestanden in `review/` en `BUILD-LOG.md` zijn niet gelezen.

## Oordeel: FIX FIRST

De grote maten kloppen: alle items passen in hun envelope, de schouder houdt 5.4 mm over, de elleboog is schoon tot 125 graden en alle standen uit `pose_check.py` zijn schoon. Wat mis is, zit in de kleine verbindingen. Dertien scharnierpennen gaan door een massieve lip zonder boring. De kooi kan met zes stroken van 12 mm niet open blijven. De duimsteun heeft geen lengte en laat één wang los hangen. De knokkelarmen raken hun stang alleen op een raaklijn. Het kleine tandwiel heeft een voetcirkel binnen de steel. Een aantal bussen en stangen staat voor een kwart tot een derde in de lucht. Voor de pols staat geen grens, en twee samengestelde standen binnen de genoemde hoeken botsen of komen onder 2 mm. Geen van de fixes verplaatst een bot of een envelope: het zijn plaatselijke getallen, hieronder nagerekend.

## Bevindingen, de ernstigste eerst

### 1. Dertien pennen gaan door een lip zonder boring

Waar: `40_hand`, items `kootjes`, `middenhandstangen`, `duimsteun`, `pinkstomp`, en `beweging.vingers.regel`.

Rekenwerk. Een lip is een schijf r 0.0080 op z -0.0038 tot +0.0038 (duim: r 0.009, z -0.0043 tot +0.0043) in de oorsprong van het volgende bot. De pen r 0.0025 loopt van wang tot wang door dat middelpunt en hangt aan het vorige bot. Nergens staat een boring. De pen ligt dus over zijn volle straal van 2.5 mm in het massief van de lip, over 0.0076 lengte bij de vingers (149 mm3) en 0.0086 bij de duim (169 mm3). Het gaat om 13 gewrichten: 4 knokkels (met de pinkstomp), het eerste duimgewricht, 2 duimgewrichten en 6 vingergewrichten. `pose_check.py` meet snijdende driehoeken tussen botten en verwacht volgens zijn eigen kop "de pen in de boring"; de elleboog heeft die wel (pen r 0.0065, `boring_r` 0.0068).

Fix. Elke lip krijgt `boring_r` 0.0028 om z, door de hele dikte. Zet het in `kootjes.vorm`, `kootjes.duim`, `pinkstomp.vorm` en in `beweging.vingers.regel`.

Bewijs. Speling om de pen 0.0028 - 0.0025 = 0.3 mm, gelijk aan de elleboog (0.0068 - 0.0065). Er blijft 0.0080 - 0.0028 = 5.2 mm lip om het gat (duim 6.2 mm). Geen ander getal verandert, dus de gemeten standen blijven gelden.

### 2. De kooi kan niet open blijven, en het pad van de stroken staat er niet

Waar: `20_bovenarm`, item `kooi`: `stroken` (6 stuks, `breed` 0.012), `kroonplaat` (r 0.016) en de `note` ("Tussen de stroken blijft de kooi OPEN").

Rekenwerk. De voeten staan op de kraag op 90, 126, 162, 198, 234 en 270 graden, hart op asstraal 0.0274. Hart tot hart is dat 2 x 0.0274 x sin(18) = 16.9 mm, dus 4.9 mm lucht tussen stroken van 12 mm, en aan de binnenrand van de voet (asstraal 0.0204) 12.6 mm tegen 12 mm breedte: 0.6 mm. Gezien vanaf de kroonas liggen de voeten op peiling -29.1, -23.1, -8.9, 8.9, 23.1 en 29.1 graden: ze staan dus bijna achter elkaar. Als grootcirkel van voet naar kroonplaat op r 0.057 is de lucht tussen de stroken:

| Paar | Aan de voet | Op 25% | Op 50% | Op 75% | Open over |
|---|---|---|---|---|---|
| 90/126 | 5.0 mm | -6.2 | -7.1 | -8.7 | 7% van de lengte |
| 126/162 | 5.0 | 0.7 | -1.7 | -5.1 | 34% |
| 162/198 | 5.0 | 2.9 | -0.1 | -4.0 | 49% |
| 234/270 (vanaf 234) | -6.1 | -6.6 | -7.6 | -9.1 | 0% |

De buitenste paren zijn over 93 tot 100% van hun lengte één plaat. Laat je de stroken uitwaaieren naar eindpeilingen -75 tot 75, dan blijft 90/126 nog over 93% dicht (kleinste lucht -6.7 mm). Het pad zelf staat er niet. Een grootcirkel blijft 56.6 graden van k (grens 75). Een meridiaan om X komt op 95.7 graden (strook 90) en 98.1 graden (strook 270) en breekt de regel van 75 graden.

Fix. `stroken.breed` 0.006 in plaats van 0.012, dezelfde voeten, en een pad erbij: "grootcirkel op de schil van de voet naar een eigen eindpunt op 0.012 van de kroonas, op peiling -90, -54, -18, 18, 54 en 90 voor de voeten 90, 126, 162, 198, 234 en 270; peiling 0 is [0.9848, 0, -0.1736], peiling 90 is [0, -1, 0]". Wil je brede stroken houden, dan moet de zin over OPEN uit de note.

Bewijs. Met 6 mm en die eindpunten: lucht aan de voeten 10.9 mm; over de eerste 80% van de lengte minstens 1.0 mm bij de buitenste paren en 3.6 tot 4.4 mm bij de binnenste; eindpunten op de plaat 7.4 mm hart tot hart (1.4 mm lucht). Grootste hoek tot k 56.8 graden. De lampas ligt 4.1 mm van het hart van strook 162 en van strook 198, dus het plaatje r 0.016 rust op beide. Een tweede variant is ook nagerekend: 4 stroken van 0.009 op de voeten 126, 162, 198 en 234 met eindpeilingen -75, -25, 25 en 75 geeft minstens 1.6 mm lucht en 54.2 graden tot k; de steun van de lamp is daar niet nagerekend. De banden op 30 en 55 graden van de kroonas blijven goed (grootste hoek tot k 33.4 en 25.9 graden).

### 3. De duimsteun heeft geen lengte en één wang hangt alleen aan de pen

Waar: `40_hand`, item `duimsteun`.

Rekenwerk. Het duimgewricht ligt in het handsegment op [0.0199, 0.0136, 0.0258]. Het dichtste punt van het handblok ligt 7.9 mm verder, en in het segment van `thumb_01_r` op [-0.0006, -0.0026, -0.0074]: in het scharniervlak 2.7 mm van de as, met de bovenkant van het blok op z -0.0065. De wangen hebben r 0.0095. Een strip "van het dichtste vlak recht naar het gewricht" is in het vlak dus 2.7 mm lang, korter dan de straal van de wang: er blijft geen strip over. De wang op z -0.005 tot -0.009 zit 2.5 mm diep in het blok, wat de note toestaat. De wang op z +0.005 tot +0.009 begint 11.5 mm boven het blok en wordt alleen door de pen r 0.0025 gehouden. Welk vlak "het dichtste vlak" is, staat er niet.

Fix. Vervang de strip door een C-brug in het segment van `thumb_01_r`, op 265 graden in het scharniervlak (0 = langs de duim, positief naar de palm): twee armen van 0.004 dik op z -0.009 tot -0.005 en +0.005 tot +0.009, 0.010 breed, van het gewricht tot straal 0.0155, en een rug van straal 0.0105 tot 0.0155 over z -0.009 tot +0.009.

Bewijs. De brug blijft in alle standen van de hand minstens 5.5 mm van elk ander bot en 31.4 mm van de pols. Tegen de lip en de hals van `thumb_01_r` blijft de bedoelde zijspeling van 0.70 mm (0.005 - 0.0043). De rug ligt 2.96 mm van het blok, dus de brug zit aan het blok vast via de onderste arm en wang, die in het blok lopen.

### 4. De knokkelarmen pakken de middenhandstang niet

Waar: `40_hand`, item `middenhandstangen`, veld `einde`.

Rekenwerk. De stang heeft r 0.0045 en stopt 0.0095 voor de knokkel. De wangen en hun armen staan op z 0.0045 tot 0.0070 aan weerszijden, in het segment van het eerste kootje. De binnenkant van een arm ligt dus precies op de straal van de stang: een raaklijn, geen overlap. De stang ligt ook niet in het middenvlak van de wangen (hoek -2.39, +0.05, -2.93 en -1.36 graden; het stangeinde ligt 0.40, 0.01, 0.49 en 0.22 mm uit het vlak voor index, middle, ring en pinky). Daardoor snijdt één arm 0.40, 0.01, 0.49 en 0.23 mm in de stang en mist de andere hem met 0.39, 0.01, 0.48 en 0.22 mm. De dikte en breedte van deze armen staan er niet; bij de kootjes wel (0.0025 dik, 0.010 breed).

Fix. Geef elke middenhandstang een verdikking r 0.006 over de laatste 0.008 (van 0.0175 tot 0.0095 voor de knokkel), en zet de armen op 0.0025 dik en 0.010 breed zoals bij de kootjes (met die maten is gerekend).

Bewijs. De slechtste arm ligt 0.0045 + 0.00049 = 0.00499 van de stangas; met r 0.006 grijpt hij 1.0 mm in de verdikking. Dat is dezelfde verhouding als bij een kootje, waar de armen op 0.0045 om een schacht r 0.006 zitten. De lip van het eerste kootje houdt 1.36 tot 1.52 mm tot de verdikking, en het dichtste andere bot blijft op 4.67 mm (vuist).

### 5. Het kleine tandwiel heeft een voetcirkel binnen de steel

Waar: `10_schouderbasis`, item `tandwiel_klein`.

Rekenwerk. `r_voet` 0.0135 is kleiner dan de steel, r 0.014. Tussen de 12 tanden is er dus geen tandwiellichaam: de voet ligt 0.5 mm in de steel. Het grote tandwiel is goed (0.021 tegen 0.014).

Fix. `r_voet` 0.0145. `r_tand` blijft 0.016.

Bewijs. Er blijft 0.5 mm lichaam om de steel en 1.5 mm tandhoogte. Het verste punt blijft wortel(0.047^2 + 0.016^2) = 0.0497, onder 0.050. Omdat `r_tand` niet verandert, blijft de kleinste speling van de schouder 5.4 mm.

### 6. Voeten die voor een deel in de lucht staan

Rekenwerk, per voet het deel van het eindvlak dat op metaal staat:

| Voet | Nu | Op metaal | Fix | Na de fix |
|---|---|---|---|---|
| `bus_B` op klem 1 | [0.196, 0.044, 0.006], hart 0.0365 van het middelpunt tegen een ring tot 0.036 | 68.5% (ring alleen 42%) | [0.196, 0.046, 0.0] | 82.2%; de rest is de gleuf van 2 mm in de lip |
| `bus_C` op klem 1 | [0.222, 0.040, 0.0] | 84.2% | geen fix nagerekend | |
| `bus_C_eind` op klem 2 | [0.333, 0.040, 0.0] | 97.5% | niet nodig | |
| `dunne_stangen` (bovenarm) op klem 1 | `as_op` r 0.0225 op 250 en 290; het eindvlak ligt op 0.02714 tot 0.03314 van het middelpunt, de wand op 0.029 tot 0.036 | 74.5%; 1.86 mm hangt boven de boring | `as_op` r 0.0245 | 0.02913 tot 0.03513: 100% |
| `bussen_D` op klem 2 | straal 0.034 in de formule | 88.7% | 0.033 in plaats van 0.034 | 100% |
| `bussen_D_eind` op polsklem A | r 0.031; de busrand komt op 0.034, de ring stopt op 0.033 | 88.6% | r 0.030 | 100%, 1.2 mm van de uitsparing |

Bewijs bij de dunne stangen op r 0.0245: 4.1 mm tot de kraagbouten op 247.5 en 292.5 (nu 6.1 mm), 5 mm tot de hoofdbuis, en aan de voorkant komt de buitenrand op Y -0.0260 bij X 0.196, waar de buigkantregel 0.52 x 0.0817 = 0.0425 toelaat.

Op de flens van de schouderbasis staan de bussen op een rand van 0.008 dik. De bussen SA, N1 en N2 (doorsnee 0.010) steken er aan elke kant 1 mm over. `bus_H` (doorsnee 0.016) steekt 4 mm over en snijdt 2.4 mm in de wand van de kom. Dat is hetzelfde bot, dus geen botsing, maar de versieregel zegt dat ze "op de rand van de flens" staan. Hiervoor is geen fix nagerekend.

### 7. De pols heeft geen grens, en twee samengestelde standen gaan mis

Waar: `beweging.pols`. Er staat `getoetst_op` (buigen en strekken 50, zijwaarts 20, rollen 60), maar geen `schoon_tot`.

Rekenwerk. De zes losse standen zijn schoon: kleinste afstand 3.9 mm (polskom tegen polssteel, buigen 50), verder 4.6 tot 11.5 mm. Samengesteld, als posematrix op `hand_r`:

| Stand | Kleinste afstand | Tussen |
|---|---|---|
| Rz(50) x Ry(-20) | 3.53 mm | polskom en polssteel |
| Ry(-20) x Rz(50) | 1.57 mm | polsklem B en de wang z + van de duimsteun |
| Rz(50) x Rx(-60) | -2.08 mm, botsing | polsklem B en de wang z + van de duimsteun |
| Rx(-60) x Rz(50) | 3.91 mm | polskom en polssteel |
| Rx(+60) x Rz(50) | 4.25 mm | polskom en polssteel |

Kantelen zonder rollen, per richting (0 = naar de palm, 90 = duimkant, 180 = strekken, 270 = pinkkant), in stappen van 2 graden:

| Richting | 0 | 30 | 60 | 90 | 120 | 150 | 180 | 210 | 240 | 270 | 300 | 330 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Minstens 2 mm tot | 62 | 48 | 42 | 50 | 60 | 66 | 66 | 66 | 58 | 60 | 62 | 62 |
| Botst bij | 74 | 56 | 48 | 56 | 66 | 78 | 82 | 76 | 64 | 66 | 78 | 78 |

Van 0 tot 90 botst polsklem B met de wang z + van de duimsteun. Bij 120, 150 en 210 tot 270 raken de bussen E van polsklem B en van het handblok elkaar. Bij 180 en 330 is het de polskom tegen de polssteel, bij 300 polsklem B tegen het handblok.

Fix. Zet de rij "minstens 2 mm tot" als `schoon_tot_per_richting` in `beweging.pols`, met de zin "rollen tot 60 met de hand recht; bij een gebogen hand alleen als rol om de armas (Rx x Rz), niet als rol om de eigen as van de hand gevolgd door buigen (Rz x Rx)". Een afschuining van 2 x 2 mm op de voorrand van polsklem B is nagerekend en lost het niet op: Ry(-20) x Rz(50) wordt 2.06 mm, maar Rz(50) x Rx(-60) blijft -1.05 mm, en de grenzen in richting 30, 60 en 90 worden 50, 44 en 52 graden.

Bewijs. De tabel is de meting zelf. De losse standen vallen erbinnen (50 in richting 0 en 180, 20 in richting 90 en 270).

### 8. Tekst die niet met de getallen klopt

- `conventions.symmetry` zegt "dunne stangen op 250 en 290". Dat klopt voor de bovenarm. De onderarm heeft één `dunne_stang` op 270. Vervang door "bovenarm 250 en 290, onderarm 270".
- `beweging.elleboog.regel` zegt dat de onderarm binnen 0.055 van de elleboog "binnen 0.0363 van de pen" blijft. Dat geldt voor de tong en de tonghals (verste hoek 0.03634). De hoofdbuis van de onderarm ligt in die zone van X 0.310 tot 0.3327, dus op 0.0323 tot 0.055 van de pen. De standen zelf zijn schoon; de zin is te ruim. Vervang door "de tong en de tonghals blijven binnen 0.0364 van de pen".
- `beweging.vingers.regel` geeft voor elk scharnier een lip r 0.0080 op z -0.0038 tot +0.0038 en een schacht r 0.006 vanaf x 0.0095. Het item `kootjes.duim` geeft lip r 0.009 op z -0.0043 tot +0.0043 en schacht r 0.007 vanaf x 0.011. De regel noemt de duim alleen bij de wangen. Vul de duimmaten aan in de regel.
- "Hoek 200 en 340" van de bussen D betekent op klem 2 een hoek om het middelpunt van de ring ([0.363, 0.008 + 0.034 sin h, 0.034 cos h], om de armas 186.5 en 353.5 graden) en op polsklem A een hoek om de armas. De kabel D verwijst in `van` en `naar` twee keer naar "hoek 200 en 340". Schrijf bij klem 2 "om het middelpunt van de ring".
- De schouderregel zegt dat alles vanaf de kraag binnen 45 graden van +X blijft. De hoepel van kabel B komt op 44.9 tot 45.5 graden, afhankelijk van de kromme, en `bus_B_eind` op 44.4. In de zwaai blijft de hoepel 18.8 mm van `bus_H`, dus er botst niets; de regel wordt met 0.5 graad overschreden.

### 9. Getallen die ontbreken

Zonder deze getallen kiest elke bouwer zelf:

- De breedte van de platte hals van een kootje. Gerekend is met y -0.005 tot +0.005; alle uitkomsten voor de hand gelden bij die keuze.
- De straal van de schacht en de lengte van de hals van `thumb_03_r`: `topkootje` zegt r 0.0055, `duim` zegt r 0.007. Met beide zijn de vier handstanden schoon.
- De dikte van de armen bij de duimwangen.
- De plaats en de maat van de klinknagels op polsklem A (8) en polsklem B (6).
- De plaats langs X van de klinknagels en de lipbout op klem 1 en klem 2.
- De beginhoek van de flensbouten.
- De hoogte van de twee `randen` op de huls van de hoofdbuis. De zijstangen raken de huls r 0.019 (0 mm ruimte), de dunne stangen houden 0.5 mm.
- Welke stang de spanner op `x_midden` 0.12 krijgt en welke die op 0.145.
- Welke kant van de D-ring plat is, en waar de drie klinknagelstroken van de kom lopen. De ring van de tophaak ligt 1.34 mm van de komwand.

## Marges onder 2 mm

Buiten wat hierboven staat:

- Elleboog op 125 graden: 1.62 mm tussen de ring van klem 1 en de ring van klem 2, bij [0.2231, -0.0292, 0]. Het bestand zegt 1.6. Op 126 graden 0.61 mm, op 127 graden -0.36 mm.
- Buigkantregel: klem 1 houdt 0.96 mm over, klem 2 0.76 mm (het bestand zegt 0.8). Klem 2 begint op 0.0553 van de elleboog, 0.3 mm buiten de zone van 0.055.
- Bedoelde spelingen in de scharnieren: lip tegen wang 0.67 mm, hals tegen arm 0.67, schacht tegen wang 0.95, lip tegen stang 1.36, lip tegen schacht 1.45, duimwang tegen schacht 1.46 tot 1.50, polskom tegen polskogel 0.50, tong tegen vorkplaten 2.00.
- Op hetzelfde bot: bus E op polsklem B tot de polskom 0.5 mm, de boutjes van de naafschijf tot de ringen 0.25 mm, de messing huls van de onderarm tot de hoofdbuis 0.5 mm, de spanner tot de hoofdbuis 1.0 mm.
- Tegen de envelope: tong 1.2 mm, polskogel 1.2, naafschijf 1.3, polskom 1.5, de lip met bout van klem 2 1.2 (r 0.0528 tegen 0.054), de stompkom met leren rand 0.8 (Y -0.0592 tegen -0.060).
- Net boven de grens: handblok tot de lip van `thumb_01_r` 2.16 mm in alle standen.

## Wat geslaagd is

- Passen: 0 van de 175 vormen steekt buiten zijn envelope. `tools/envelope_check.py parts.json` geeft 0 problemen.
- Tabel `botten` tegen `kaders.json`: grootste verschil 0.00005. De assen c, k, omhoog, voor en lateraal kloppen. De bussen SA, N1, N2 en H staan op 0.076 langs c en 0.040 van de as, radiaal binnen 0.02 graden. Kogelpan: verste punt 0.0546 (grens 0.055), 34.5 graden (grens 35). Kroonplaat: rand op hoogstens 71 graden van k (grens 75).
- Schouder: in de zes standen 17.7 tot 117 mm. In de zwaai (30, 45 en 60 graden, as om de 15 graden, draai -60 tot 60) is de kleinste speling 5.45 mm, tussen de volle kap van 75 graden en `tandwiel_klein`. Dat bevestigt de 5.4 mm van het bestand. De echte stroken houden 13.3 mm, de kogelpan 7.8, de kraag 13.4.
- Elleboog op 0, 39 en 90 graden: alleen de bedoelde 2.00 mm van tong tot vorkplaten.
- Hand: open, greep, vuist en duim alleen zijn schoon. Kleinste afstand buiten de scharnieren in de vuist: 2.90 mm (wang van `index_02_r` tegen de pen van `middle_02_r`).
- Klemmen: zijstangen in de boring van klem 1 komen op 0.0216 + 0.0075 = 0.0291 tegen 0.029, in klem 2 op 0.01872 + 0.006 = 0.02472 tegen 0.0245. De stangen grijpen dus 0.1 en 0.2 mm in de wand.
- Tandwielen: gelijke steek, 2 pi x 0.024 / 18 = 2 pi x 0.016 / 12 = 8.38 mm.
- Kabels: B voet tot voet 0.1614 als lijnstukken en 0.159 als kromme (opgegeven 0.16), grootste asstraal 0.075. C strak op 125 graden 0.1697 tot 0.1793 tegen 0.185 lengte, dus hij is lang genoeg. A blijft op r 0.0883 tot 0.104 van het gewricht (regel: minstens 0.085), 42.8 mm van B en 7.4 mm van de zijstang op 135.
- Aantallen: 12 kootjes in de lijst, 6 strookhoeken, 2 banden, 2 dunne stangen, 4 middenhandstangen. Gedeelde hoeken zonder botsing: zijstangen en polsstangen op 45 en 135 aan weerszijden van polsklem A (6 mm ring ertussen), klinknagels van de klemmen op 30 en 150 naast de raaklijnen van de zijstangen (29.8 en 150.2, 27.4 en 152.6), kraagbouten op 247.5 en 292.5 naast de dunne stangen op 250 en 290.

## Niet na te rekenen

- De top van kabel C op Y 0.097 samen met de lengte 0.185: twee eisen voor een pad dat niet gegeven is. Een S-bocht van 0.1823 past in de bouwstand, meer is niet te zeggen.
- De lengte 0.3 van kabel A: de koorden tussen de punten tellen op tot 0.2999, een vloeiende kromme door dezelfde punten tot 0.3086. Welke van de twee bedoeld is en welk soort kromme, staat er niet. `grootste_r_van_het_gewricht` 0.108 is op deze kromme 0.104; het juiste getal hangt van de kromme af.
- De paden van de kabels D en E: "via" staat in woorden, zonder punten.
- "Met de vingers in de vuist snijdt de duim vanaf 9/15/15" (`beweging.vingers.grenzen`): in dit model houdt de duim op 9/15/15 nog 2.5 mm (1.07 mm met een duimtop r 0.007) en botst hij bij 12/18/18 (-1.95 mm). De uitkomst hangt af van de schacht van `thumb_03_r` en van de halsbreedte, die niet vaststaan.
- "Bij 80 graden per gewricht ligt de wijsvingertop tegen zijn eigen middenhandstang": hier 0.06 mm, dus bevestigd binnen de rasterstap, niet scherper.
- Alles aan klinknagels, stroken op de kom en de D-ring: zonder plaats of maat valt er niets te meten.
- Kabels met `bones` (A, C en E) doen in `pose_check.py` niet mee en zijn alleen in de bouwstand gemeten.
