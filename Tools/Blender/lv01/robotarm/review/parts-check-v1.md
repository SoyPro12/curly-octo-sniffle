# Keuring van parts.json (robotarm LV01), fijne ronde

Gekeurd bestand: `parts.json` van 23 dec 2026 20:11 (md5 `8a31d5be…`), samen met `kaders.json` en `armkit.py`.
Niets gewijzigd behalve dit verslag. Maten in meter, tenzij er mm staat. Hoeken volgens `kit.polar` (0 = +Z, 90 = +Y).

Hoe gerekend: met de hand en met kleine numpy-scripts in
`/tmp/claude-0/-home-user/3c151d9c-96e1-5cb0-95c6-8cb12f867010/scratchpad/inspecteur1/` (buiten de projectmap).
De scripts bouwen elk item als wiskundige vorm (cilinder, ring, blok, bol) uit de getallen van het bestand, bemonsteren
het oppervlak om de 0,7 tot 1 mm en meten de afstand tot de andere vorm. Een gemeten speling is dus op ongeveer 0,5 mm
juist. Waar het bestand zwijgt heb ik een aanname gedaan en die staat erbij.

`tools/envelope_check.py`: 5 delen, 7 paren die ruimte delen, 0 fouten. Alle `attaches_to` raken elkaar. De grove
ronde ziet dus niets; alles hieronder zit binnen de enveloppen.

## Oordeel: FIX FIRST

De gewrichten zelf kloppen: schouder, elleboog en pols zijn in alle opgegeven standen schoon, en de botten in
`parts.json` zijn gelijk aan `kaders.json` (grootste verschil 0,00005). Wat niet klopt zit op drie plaatsen.
Eén: de bovenarm en de onderarm hangen niet aan elkaar. De hoofdbuis raakt de kraag niet (3,5 mm lucht rondom) en
beide klemringen zweven om de buizen zonder iets te raken, met de kabelbussen erop. Twee: de hand. De middenhandstangen
lopen door de lip van het eerste kootje, de duim gaat in elke greep- of vuiststand 5 tot 6 mm door de vingers, de
scharnierwangen van buurvingers raken elkaar in de vuist, en `parts.json` en `tools/pose_check.py` toetsen
verschillende vingerstanden. Drie: een reeks plaatsen waar tekst en getal elkaar tegenspreken (kooistroken op de
kraagrand, de schouderregel, de envelop van de bovenarm) of waar een bouwer moet gokken. Alles is met getallen te
herstellen; geen enkele bevinding vraagt een ander ontwerp.

## Bevindingen, ernstigste eerst

### 1. De hoofdbuis van de bovenarm raakt de kraag niet (CONTACT)

- Wat: `20_bovenarm/hoofdbuis` begint op X 0.062 met r 0.0165. `kraag` is een ring r 0.020 tot 0.043 op X 0.050 tot
  0.062. Het gat van de kraag (r 0.020) is groter dan de buis (r 0.0165).
- Rekenwerk: 0.020 − 0.0165 = 3,5 mm lucht rondom; de buis begint bovendien pas op het ondervlak van de kraag.
  Script: `hoofdbuis ~ kraag = 3,50 mm`. Het enige contact van hoofdbuis, brug, vork, pen en naafschijf met de
  schouderkant is een raaklijn: huls r 0.019 + zijstang r 0.0075 = 0.0265 = de asafstand van de zijstangen.
- Fix: `kraag.r = [0.0165, 0.043]` en `hoofdbuis.x = [0.050, 0.236]`.
- Nagerekend: buis door het kraaggat `−0,00 mm` (passend), buis op de bodem van de kogelpan (X 0.050, r_uit 0.022 ≥
  0.0165) `0,00 mm`, kogelpan op kraag `0,00 mm`.

### 2. Klem 1 en klem 2 zweven; de zijstangen van de onderarm beginnen in de lucht (CONTACT)

- Wat: beide klemringen staan 8 mm uit het midden en "omsluiten" de buizen, maar niets raakt de boring.
- Rekenwerk klem 1 (middelpunt Y 0.008, boring r 0.0325):
  zijstang-as op (Y 0.01874, Z ±0.01874), afstand tot het ringmidden √(0.01074² + 0.01874²) = 0.0216, plus r 0.0075 =
  0.0291 → 3,4 mm lucht. Hoofdbuis: 0.008 + 0.0165 = 0.0245 → 8,0 mm lucht. Dunne stangen: 0.0291 + 0.003 = 0.0321 →
  0,36 mm lucht, en hun eindvlak op X 0.196 ligt in het gat, niet op de wand.
- Rekenwerk klem 2 (boring r 0.031): zijstang √(0.00862² + 0.01662²) + 0.006 = 0.0247 → 6,3 mm lucht. Hoofdbuis
  0.008 + 0.014 = 0.022 → 9,0 mm lucht. De dunne stang raakt de boring in één punt (0.028 + 0.003 = 0.031).
- Gevolg: klem 2 draagt `bus_C_eind` en de twee D-busjes en hangt aan één punt. De zijstangen van de onderarm
  beginnen op X 0.333 midden in de boring. Klem 1 draagt bus B en C en hangt alleen binnen de tolerantie aan twee
  dunne stangen.
- Fix: `klem_1.r = [0.029, 0.036]`, `klem_2.r = [0.0245, 0.036]`, en de messing huls van de onderarm
  `x_op_45 = [0.366, 0.396]` (de oude huls op 0.345 tot 0.385 zou anders in de klem zitten: 0.0187 + 0.009 = 0.0277 >
  0.0245). Buitenstraal, middelpunt en lip blijven, dus de buigkantregel verandert niet.
- Nagerekend: zijstangen in klem 1 `−0,10 mm` (geklemd), in klem 2 `−0,22 mm`; dunne stang van de onderarm landt op
  de wand (ringafstand 0.025 tot 0.031, wand vanaf 0.0245); D-busjes op r 0.034 ± 0.003 binnen de wand; nieuwe huls
  3,0 mm van klem 2, 4,0 mm van de hoofdhuls, 0,5 mm van de hoofdbuis; elleboog 0/39/90/125 opnieuw gedraaid: 2,00 /
  2,00 / 2,00 / 1,63 mm, zoals voorheen. Bus C staat daarna met 8 van zijn 10 mm op metaal (wand Y 0.037 tot 0.044).

### 3. De duim gaat door de vingers in greep en vuist; parts.json en pose_check.py toetsen andere standen (BEWEGING)

- Wat: `beweging.vingers.getoetst_op` zegt open −25, vuist +45 en +80 per gewricht. `tools/pose_check.py` toetst
  `hand_open (−23, −15, −10; duim −10, −15, −8)`, `hand_greep (40, 50, 30; duim 15, 25, 25)` en
  `hand_vuist (60, 80, 55; duim 25, 35, 35)`. Geen van de twee reeksen is schoon.
- Rekenwerk (echte gewrichten en scharnierassen uit `botten`, kootjes met de maten uit het bestand):

  | stand | diepste doorsnijding |
  |---|---|
  | parts.json vuist +45, alle vijf | `thumb_03` lip door `ring_03` schacht: −5,2 mm |
  | parts.json vuist +80, alle vijf | wang van `thumb_01` door lip van `middle_03`: −3,8 mm |
  | pose_check hand_greep | `thumb_03` schacht door wang van `middle_02`: −6,3 mm |
  | pose_check hand_vuist | `thumb_02` schacht door lip van `index_03`: −5,9 mm |
  | pose_check hand_open, parts.json open −25 | schoon, kleinste speling 4,3 mm |

  De duim kromt om zijn eigen as naar +Y, dwars door de baan van de vingertoppen. Met de vingers in greep is de duim
  schoon tot (6, 10, 10) en snijdt vanaf (9, 15, 15); in de vuist schoon tot (10, 14, 14).
- Fix: één reeks standen, in beide bestanden gelijk:
  `open: vingers −23/−15/−10, duim −10/−15/−8`; `greep: vingers 40/50/30, duim 5/8/8`;
  `vuist: vingers 60/80/55, duim 8/11/11`; `duim alleen: 60/60/60 met de vingers in rust`.
- Nagerekend (met de dunnere wangen van bevinding 5): open 4,33 mm, greep 4,06 mm, vuist 3,00 mm, duim alleen +45 en
  +60 elk 4,33 mm. Kleinste speling zit telkens tussen de wangen van `index_02`/`middle_02`/`ring_02`.

### 4. De middenhandstangen lopen door de lip van het eerste kootje (BOTSING, ander bot)

- Wat: `middenhandstangen.van_naar` loopt "naar de oorsprong van `<vinger>_01_r`". Daar zit de lip van het kootje
  (schijf r 0.0080, z ±0.0038) en de pen.
- Rekenwerk: stang r 0.0045 tot in het midden van een schijf r 0.0080: script `lip ~ mc_stang = −4,2 mm`, hals
  −1,6 tot −4,4 mm. De stang hangt aan `hand_r`, de lip aan het vingerbot: `pose_check` meldt dit al in de stand
  "bouw".
- Fix: de stang stopt 0.0095 vóór de oorsprong van `<vinger>_01_r` (dezelfde maat als "schacht tot lengte − 0.0095"
  bij de kootjes); daarna alleen de twee wangen.
- Nagerekend: lip tot stangeinde 1,36 mm, hals tot stang 1,26 mm bij +80, schacht tot stang 2,19 mm bij +80.

### 5. Scharnierwangen van buurvingers raken elkaar in de vuist; wijsvingertop raakt zijn eigen stang (BEWEGING)

- Wat: de scharnierassen van index, middle en ring lopen 9 tot 10 graden uiteen, dus de vingers komen bij het krommen
  naar elkaar toe.
- Rekenwerk, wangen op z 0.0045 tot 0.0080, duim in rust:

  | vingers | kleinste speling tussen buren | `index_03` top tot eigen middenhandstang |
  |---|---|---|
  | rust | 8,06 mm | 40,4 mm |
  | +45 | 1,48 mm (`index_02` × `middle_02`) | 33,6 mm |
  | pose_check greep | 2,08 mm | |
  | pose_check vuist | 1,02 mm (`ring_02` × `middle_02`) | |
  | +60 | 0,21 mm | 22,4 mm |
  | +70 | −0,25 mm | 8,8 mm |
  | +80 | −0,51 mm | 0,06 mm |

  De schroefkop "op de buitenkant" van elk kootje (hoogte niet gegeven) moet nog in die spleet. Bij +80 ligt de top van
  de wijsvinger tegen zijn eigen stang (in het vlak: MCP 103°, PIP 95°, DIP 92,5°, top op 4,6 mm van de stang-as,
  nodig 0.0045 + 0.0055 = 10 mm) en de rubber dop komt daar nog bij.
- Fix: wangen van de vingers op `z 0.0045 tot 0.0070` (duim blijft 0.005 tot 0.009), schroefkop hoogstens 0.001, en
  de toets "+80 per gewricht" vervangen door de vuist van bevinding 3 (of hoogstens +75 gelijkmatig).
- Nagerekend met z tot 0.0070: +45 → 3,46 mm; greep → 4,06 mm; vuist (60, 80, 55) → 3,00 mm; +75 → 1,51 mm en top
  tot stang 3,77 mm. Bij +80 blijft de top op 0,06 mm: die stand is met deze kootjes niet haalbaar.

### 6. Duim +80 per gewricht: de top zit in de polskogel (BEWEGING)

- Rekenwerk: duim alleen, vingers in rust: +45 → 4,34 mm; +60 → 4,33 mm; +70 → 3,63 mm (`thumb_03` tot
  `polskogel`); +80 → −1,71 mm in de polskogel en 0,32 mm van de polssteel.
- Fix: duim niet verder toetsen dan +60 per gewricht (zie bevinding 3). Nagerekend: 4,33 mm.

### 7. Duimscharnier: de schacht begint op de rand van de wang, en de wangen staan om de verkeerde as (BOUWBAAR)

- Wat: "duim 15 procent zwaarder" geeft wangen r 0.0095 en schacht r 0.007, maar de schacht begint nog op x 0.0095.
  De wangen van `thumb_01_r` staan in zijn eigen segmentruimte; de as van `thumb_02_r` wijkt 4,06° af.
- Rekenwerk: schacht ~ wang: 0,00 mm bij `thumb_01` in de duimsteun, −0,05 tot −0,52 mm bij `thumb_02` in `thumb_01`.
  Scheefstand op de wangrand: 0.0095 × sin 4,06° = 0,67 mm, tegen 0,7 tot 1,2 mm speling naast de lip.
- Fix: voor de duim `hals tot x 0.011, schacht van 0.011 tot lengte − 0.011`; de wangen en de pen aan het einde van
  `thumb_01_r` om de `scharnieras_z` van `thumb_02_r` ([−0.4941, 0.1558, 0.8553]).
- Nagerekend: schacht ~ wang 1,50 mm over −25 tot +60 (0,98 mm als alleen de schacht verschuift).

### 8. De kooistroken kunnen niet op de buitenrand van de kraag beginnen (CONTACT, tekst tegen getal)

- Wat: `kooi` ligt op een bol r 0.054 tot 0.060. De note laat de stroken beginnen op "de buitenrand van de kraag
  (r 0.043 op X 0.050 tot 0.062)".
- Rekenwerk: die rand ligt op √(0.050² + 0.043²) = 0.0659 tot √(0.062² + 0.043²) = 0.0755 van het gewricht, dus 3,9
  tot 13,5 mm buiten de schil (max 0.062). De schil snijdt het bovenvlak van de kraag (X 0.050) op asstraal
  √(0.054² − 0.05²) = 0.0204 tot √(0.060² − 0.05²) = 0.0332. Daar ligt wel kraag (r 0.020 tot 0.043).
  Op asstraal 0.0204 liggen de stroken 165 en 195 hart op hart 2 × 0.0204 × sin 15° = 10,6 mm uit elkaar bij 12 mm
  breedte: 1,4 mm overlap.
- Fix: note wordt "de stroken staan op het bovenvlak van de kraag (X 0.050), asstraal 0.0204 tot 0.0332, hart op
  0.0274"; `beginnen_op_de_kraag_bij_hoeken = [90, 126, 162, 198, 234, 270]`.
- Nagerekend: bij 36° is de hartafstand 12,6 mm op 0.0204 (0,6 mm vrij) en 16,9 mm op 0.0274. Alle voeten liggen
  hoogstens 53,3° van k (hoek 270; hoek 90: 51,9°; hoek 180: 17,5°), ruim binnen 75. De voet raakt de kogelpan 1,6 mm (zelfde bot, gelast). Bus B_eind (hoek 110, op de rand
  r 0.043) blijft vrij van de stroken, die nu binnen r 0.0332 staan.

### 9. De naafschijf steekt uit de envelop van de bovenarm (PASSEN)

- Rekenwerk: 0.2777 + 0.026 = 0.3037 > envelop max X 0.302 (1,7 mm). `kit.report` meldt dit als OUT.
- Fix: `20_bovenarm.envelope.max[0] = 0.305`. Nagerekend: alle andere items van 20 liggen binnen (X −0.032 tot
  0.2997, r tot 0.0738); 10 en 30 passen (10: X −0.1205 tot 0.034, Z tot 0.1138; 30: X 0.2572 tot 0.5465, r tot
  0.0464); 40 in rust X 0.5382 tot 0.7209, Y −0.0522 tot 0.0532, Z −0.0232 tot 0.0817.

### 10. De schouderregel wordt door vijf items niet gevolgd; er botst niets, maar de tekst klopt niet (REGEL)

- Rekenwerk per item (afstand tot het gewricht, hoek):

  | item | regel | werkelijk |
  |---|---|---|
  | `kogelpan` | binnen r 0.050, binnen 35° van +X | verste hoek √(0.050² + 0.022²) = 0.0546; hoek 34,5° |
  | `kraag` | schil 0.054 tot 0.062, binnen 75° van k | r 0.0539 tot 0.0755; tot 86,9° van k |
  | `lamp` | tot r 0.072 | rand van de ring √(0.072² + 0.016²) = 0.0738 |
  | `steel` (romp) | binnen 0.050 of buiten 0.072 | loopt van 0.030 tot 0.0733 (uitzondering staat alleen in `interfaces`) |
  | `kogel` (romp) | binnen een kegel van 36° om c | volle bol r 0.034 |

  De rest volgt de regel: tandwielen 0.0484 en 0.0496 (< 0.050) op 32,3° en 20,0° (< 36); flens, kom, haak en bussen
  0.072 tot 0.1207; kooi 0.054 tot 0.062 binnen 75°; kroonplaat 53,8° + 16,3° = 70,1°; lamp tot 53,8° van k.
- Is de regel genoeg? Ja voor de opgegeven standen. Gedraaid om het gewricht (20 + 30 star, elleboog gestrekt):
  bouwstand, hangend −30, voor 60 en achter 40 om de dwarsas, draaien ±60: kleinste speling 19,9 mm (kraag tot kogel).
  Zijwaarts +55: 18,0 mm (kooi tot groot tandwiel). Zwaai 60° om elke as loodrecht op X, samen met draai ±60:
  kleinste 5,4 mm, en dat is de kooischil (0.054) boven de tandwieltoppen (0.0496). De kooirand blijft dan 105° − 82,8°
  − 15° = 7° (6,6 mm) van de steel. Kogelpan tegen tandwielen bij 60° recht naar c: 133,8 − 60 − 35 − 36 = 2,8° in
  hoek, 8 mm in afstand.
- Fix (tekst van `beweging.schouder.regel` en `interfaces.schoudergewricht`): "romp: binnen r 0.050 en binnen 36° van
  c, of buiten r 0.072; uitgezonderd de kogel (r 0.034) en de steel (r 0.014 om c). Bovenarm: schil r 0.054 tot 0.062
  binnen 75° van k; uitgezonderd de kogelpan (binnen r 0.055, binnen 35° van +X), de lamp (tot r 0.074) en alles vanaf
  de kraag (X ≥ 0.050), dat binnen 45° van +X blijft." Note van `kogelpan`: "binnen r 0.055".
- Nagerekend: kraag tot 40,7° van +X, bus B_eind tot 44,3°; romp buiten 0.072 tot 34,2° van c (haak 47,1° op r ≥
  0.083). Op papier is 133,8 − 60 − 45 − 34,2 kleiner dan nul, dus de hoeken alleen bewijzen het niet. De scripts
  geven over alle zwaaien van 30° en 60° met draai −60/0/+60: kraag 13,4 mm (tot een flensbout met een aangenomen kop
  van 3 mm), kogelpan 7,8 mm (tot het grote tandwiel), bus B_eind 22,6 mm, lamp 24,3 mm, kabel B 19 mm. De regel is
  dus een vuistregel; de meting na de bouw blijft nodig.

### 11. Elleboog: schoon tot 125°, maar met 1,6 mm; de regeltekst mist het brugblok (BEWEGING, marge)

- Rekenwerk: onderarm gedraaid om Z door (0.2777, 0, 0): 0°, 39°, 90°: 2,00 mm (tong tussen de platen, bedoeld).
  125°: 1,63 mm tussen de voorrand van klem 2 en die van klem 1. 130°: −1,74 mm. 135°: hoofdbuis onderarm op 1,0 mm
  van het brugblok.
- Buigkantregel per item: klem 1 voorste punt Y −0.028 op a = 0.0557, toegestaan 0.0290: marge 0,97 mm. Klem 2 op
  b = 0.0553, toegestaan 0.0288: marge 0,76 mm. Hoofdbuis bovenarm 5,2 mm, brug 3,1 mm, hoofdbuis onderarm 2,8 mm.
  De tonghals breekt de regel (0.012 > 0.52 × 0.0123 = 0.0064) maar blijft binnen |Z| 0.012 en binnen 0.0363 van de
  pen; het brugblok begint op 0.0377: 1,4 mm vrij bij elke hoek.
- Wat mis kan gaan: elke klem krijgt 6 klinknagels zonder hoek of hoogte. Eén klinknagel op 270° op een van beide
  klemmen maakt van 1,63 mm een botsing.
- Fix: bij `klem_1` en `klem_2`: "geen klinknagel tussen hoek 240 en 300". In `beweging.elleboog.regel`:
  "…behalve de hoofdbuis die op X 0.236 stopt en het brugblok tot X 0.240; de onderarm blijft daar binnen 0.0363 van
  de pen".
- Nagerekend: zonder klinknagels aan de voorkant blijft de gemeten 1,63 mm bij 125° staan.

### 12. Kleine doorsnijdingen in de bundel van de bovenarm (BOTSING, zelfde bot)

- Rekenwerk: messing huls van de zijstang r 0.0105 op asafstand 0.0265: 0.0265 − 0.0105 = 0.0160 < hoofdbuis 0.0165
  → 0,5 mm in de buis. Dunne stangen op asafstand 0.0215: 0.0215 − 0.003 = 0.0185 < huls van de hoofdbuis 0.019 →
  0,5 mm in de huls (X 0.070 tot 0.105).
- Fix: `zijstangen.messing_huls.r = 0.0100`; `dunne_stangen.as_op[*].r = 0.0225`.
- Nagerekend: huls raakt de buis (0,00 mm); dunne stang 0,50 mm van de huls, 3,0 mm van de buis, spanner
  0.0225 − 0.005 = 0.0175 (1,0 mm van de buis); begin op de kraag (r 0.0195 tot 0.0255 ≥ 0.0165); einde op de wand
  van klem 1 (ringafstand 0.0271 tot 0.0331, wand 0.029 tot 0.036); voorkant Y −0.0241 tegen toegestaan 0.0425.

### 13. De lip van beide klemmen is 2 mm hoog (BOUWBAAR)

- Rekenwerk: ring buitenkant achter op Y 0.008 + 0.036 = 0.044; `lip.tot_r = 0.046`. Er blijft 2 mm voor een
  klembout en voor bussen van 10 mm doorsnee. Bus B (r 0.005 op Y 0.044) steekt 3 mm voorbij de lip en staat op
  X 0.198, 2 mm onder het bovenvlak van de klem (0.196).
- Fix: `lip.tot_r = 0.052` bij beide klemmen; bus B op `[0.196, 0.044, 0.006]`; envelop 30: `r_max 0.054`,
  `max[1] = 0.054`.
- Nagerekend: liphoek √(0.052² + 0.006²) = 0.0523 < 0.054 (lipbreedte ±0.006 aangenomen); klem 1 blijft ver binnen
  r_max 0.08; de lip zit achter (+Y) en doet in de buigkantregel niet mee.

### 14. Polsdraden E: de bussen op polsklem B staan 110° verdraaid ten opzichte van die op het handblok (TELLING)

- Rekenwerk: busjes op het handblok (x_seg 0.022, y_seg −0.008, z_seg ±0.018) liggen in de bouwruimte op
  [0.5728, −0.0190, 0.0000] (hoek 270, r 0.019) en [0.5721, 0.0143, −0.0136] (hoek 134, r 0.0198). Op polsklem B
  staan ze op hoek 20 en 160. Eén draad moet 110° om de pols, dwars over de kom.
- Fix: `polsklem_B.bussen_E`: "op r 0.022, hoek 270 en 134".
- Nagerekend: polsstangen staan op 45 + 90k op het andere vlak (X 0.512); binnenrand bus 0.0195 tegen kom 0.019;
  in alle polsstanden (buigen ±50, zij ±20, rol ±60, ook samen) ≥ 2,8 mm tot de hand, tegen 1,2 mm op hoek 20.

### 15. Polsklem A: vier uitsparingen tegen de dunne stang op 270 (TELLING)

- Rekenwerk: vier polsstangen op 45, 135, 225, 315 laten voor vier uitsparingen alleen 0, 90, 180 en 270. Op 270
  landt de dunne stang (asstraal 0.020, r 0.003: 0.017 tot 0.023) en op 200 en 340 staan de D-busjes (r 0.031).
- Fix: "vier uitsparingen op hoek 0, 90, 180 en 270, elk ±12° breed, tussen r 0.025 en 0.029".
- Nagerekend: dunne stang (tot 0.023) en zijstangen (hoek 45/135, 0.0175 tot 0.0295) blijven op metaal; D-busjes
  (hart op r 0.031, 20° naast 180 en 0) liggen op √(0.031² + 0.029² − 2 × 0.031 × 0.029 × cos 8°) = 4,6 mm van de
  dichtste hoek van de uitsparing (r 0.029, 12°); min de busstraal van 3 mm blijft 1,6 mm metaal.

### 16. Handblok: de polssteel hangt 2 mm over de rand (CONTACT)

- Rekenwerk: polssteel r 0.006 op y_seg 0; handblok y_seg −0.013 tot +0.004. 0.006 − 0.004 = 2 mm.
- Fix: `handblok.y_seg = [-0.013, 0.006]`.
- Nagerekend: lip van `thumb_01_r` tot het blok 2,67 mm (was 4,33); de vier middenhandstangen beginnen in het blok
  (y_seg −0.0120 tot +0.0014, z_seg −0.0284 tot +0.0283).

### 17. De bussen op de schouderbasis zitten voor twee derde in het metaal (CONTACT)

- Rekenwerk: SA, N1, N2 en H staan alle vier op 0.0800 langs c en 0.036 tot 0.037 van de as: precies in de hoek
  tussen flens en komwand. Van elke bus (8 mm, r 0.005) zit 21 tot 24% in de flens, 30% in de komwand, 11 tot 14% in
  de holte waar de stomp komt, en 31 tot 37% is zichtbaar. N2 steekt 2 mm boven de kom uit.
- Fix (op de rand van de flens, zoals de voet van de haak; as radiaal):
  `bus_SA op [-0.0777, 0.0189, 0.0314] wijst_naar [-0.6268, 0.5134, -0.5862]`,
  `bus_N1 op [-0.0791, -0.0168, 0.0290] wijst_naar [-0.6620, -0.3794, -0.6464]`,
  `bus_N2 op [-0.0715, -0.0313, 0.0358] wijst_naar [-0.4727, -0.7419, -0.4756]`,
  `bus_H op [-0.0306, 0.0235, 0.0767] wijst_naar [0.5514, 0.6292, 0.5477]`. `A_schouderlus.van` en
  `interfaces.kabelbussen` (SA) volgen.
- Nagerekend: voet op 0.0859 van het gewricht, top op 0.0899 tot 0.0921 (> 0.072), 32 tot 34° van c; N1 op 13,5 mm
  van de voet van de haak, SA 23,2 mm, N2 30,7 mm.

### 18. Tophaak: niet te bouwen zonder gokken, en één lezing valt uit de envelop (ONTBREKEND, PASSEN)

- Rekenwerk: voet + 0.045 × omhoog = top klopt (lengte 0.0450). Is "top" het midden van de ring, dan reikt de ring
  tot X −0.1353 of −0.1382: 5 tot 8 mm buiten envelop en `bounds` (−0.13). Staat de ring dwars op c, dan loopt
  schouderlus A (recht omhoog uit bus_SA, 20,8 mm naast de as van de haak) door de ringbuis: −0,6 mm. Bus N1 staat op
  13,0 mm van de as van de haak: een lip breder dan 16 mm raakt hem.
- Fix: bij `tophaak`: "top = het hoogste punt van de ring; ringmidden op top − 0.020 × omhoog; de ring ligt in het
  vlak van 'omhoog' en c; lip 0.012 breed, 0.004 dik".
- Nagerekend: ring X min −0.1218 (binnen −0.13), dichtste punt bij het gewricht 0.0828 (> 0.072); kabel A 12,5 mm
  van de ring; N1 5,8 mm van de ring en 13,0 − 5 − 6 = 2,0 mm van de lip; SA 14,5 mm.

### 19. Lamp en kroonplaat liggen over elkaar; "tussen twee stroken" kan niet (TEKST)

- Rekenwerk: hoek tussen `lamp.richting` en `kroonplaat.richting` is 15,0°, op r 0.060 is dat 15,7 mm hart op hart,
  bij twee schijven van r 0.016. Ze overlappen 16 mm. De stroken 165 en 195 liggen bij de lamp tegen elkaar aan.
- Fix: note van de lamp: "op de kooi, half op de kroonplaat en op de stroken 162 en 198; voet op r 0.060".
  Geen maatwijziging nodig: de lamp ligt radiaal buiten de schil.

### 20. Elleboogslang C: lengte en verste punt passen niet bij elkaar (BOUWBAAR, klein)

- Rekenwerk bij 0°: de bussen wijzen naar elkaar toe, dus de slang maakt twee S-bochten. Van busmond (0.230, 0.040)
  naar de top (0.2777, 0.092): 47,7 mm vooruit, 52 mm omhoog → bochtstraal 0.0239 (5,3 × de slangstraal, bouwbaar),
  lengte 2 × 0.0794 = 0.159 tussen de monden, 0.175 van `van` tot `naar`. Met 0.185 ligt de top op Y 0.097.
  Bij 125°: tussen de monden is 0.154 nodig (strak over de tong) tot 0.182 (op 0.040 van de pen, waar beide bussen
  aan raken); er is 0.185 − 0.016 = 0.169. De lengte volstaat.
- Fix: "verste punt op Y +0.097" en "lengte 0.185, gemeten van `van` tot `naar`".
- Nagerekend: buitenkant van de slang op 0.097 + 0.0045 = 0.1015 < 0.11 (envelop en `bounds`).

## Ontbrekende getallen (hier moet een bouwer gokken)

1. `kooi`: plaats van de twee dwarsbanden, dikte en straal van de kroonplaat in de schil, waar een strook op de
   kroonplaat eindigt, maat van het plaatje onder de lamp, diepte van het lamphuis.
2. `kraag.bouten`: welk vlak en welke kop. Op het bovenvlak ligt de bout op 157,5° onder de voet van strook 162/165
   (0.035 − 0.0035 = 0.0315 < 0.0332). Voorstel: ondervlak (X 0.062), kop r 0.0035; dan 3,6 mm van de zijstangen en
   7 mm van de dunne stangen.
3. Klemmen: breedte en dikte van de lip, maat van de klembout, hoeken en hoogte van de klinknagels.
4. `vork.platen`: de omtrek aan de voorkant. Y loopt van −0.016, het ronde einde heeft r 0.022 om de pen: is het
   einde afgesneden op −0.016 of bolt het 6 mm uit? De brug begint op −0.0165, de platen op −0.016.
5. Alle bussen: is `op` het midden van de voet? De lengte ontbreekt bij B, C, C_eind (r 0.005), de D-busjes (r 0.003)
   en de E-busjes (r 0.0025). Ik rekende met 0.008 en 0.006.
6. `basisflens.bouten`: hoogte van de kop (tot 0.0075 blijft hij buiten r 0.072).
7. `duimsteun`: breedte, dikte en loop van de lip. De wang aan de kant van het blok snijdt het handblok 0,4 mm.
8. Kootjes: hoe de wangen aan de schacht vastzitten (ik nam armen van ±0.006 breed aan), hoogte van de schroefkop,
   lengte van de pen, dikte van de rubber dop, dikte van de lip bij de duim.
9. `beweging.schouder.getoetst_op`: "voorwaarts 60" en "achterwaarts 40" hebben geen as. `pose_check.py` gebruikt de
   dwarsas van het lichaam [0.576, −0.0326, −0.8168]; zet die erbij.
10. `conventions.symmetry` zegt "kabelbussen op 90", maar A_eind staat op 180, B_eind op 110, D op 200/340.
11. `naafschijf`: stralen van de 3 ringen en de 6 boutjes. `penmoer.r 0.011`: over de hoeken of over de vlakken?
12. `stompkom`: hoe ver de leren rand uitsteekt (de kom zelf reikt tot Z 0.1138, envelop 0.116).
13. Kabels A, B, D en E: geen lengte en geen tussenpunten behalve één verste punt.

## Wat ik niet kon narekenen, en waarom

- De romp. Hij staat niet in `parts.json`. Of de kraag (r 0.043), de penmoer (Z +0.040) en klem 1 langs het lichaam
  kunnen bij "hangend −30" is niet gekeurd.
- De vrije baan van kabel A, B, D en E. Alleen de eindpunten, de bochtstralen bij de bussen en de schil 0.085 tot
  0.105 van A zijn gerekend. Kabel B is als veelhoek door het opgegeven verste punt gelegd: 19 mm van de rompdelen in
  alle schouderstanden.
- De kooi als losse stroken. Ik rekende met de volle kap (schil 0.054 tot 0.062 binnen 75° van k); dat is strenger
  dan zes stroken.
- Klinknagels, boutkoppen en schroefkoppen zonder hoogte, en alles wat een bouwer als detail toevoegt.
- Standen boven de schone grens (elleboog boven 125°, schouder boven 60°) en combinaties van gewrichten. Gedraaid is:
  schouder met gestrekte elleboog, elleboog alleen, pols alleen maal vijf vingerstanden. Met de hand: bij 125° ligt de
  pols 0,25 m en de vingertop 0,36 m van het schoudergewricht.
- Of `kaders.json` Manny juist weergeeft, of `rust_manny 38.98` klopt, en of Manny's animaties binnen de opgegeven
  standen blijven. Ik heb alleen gezien dat `botten` en `kaders.json` gelijk zijn en dat elk kind-gewricht op
  x = lengte van zijn ouder ligt (grootste afwijking 0,13 mm; bij de middenhandbotten 2,4 mm, maar daar gebruikt het
  bestand terecht de oorsprongen).
- Materialen, camera's (`views`), `origin_height` en de beelden zelf: buiten de opdracht.
- `pose_check.py` vergelijkt driehoeken van oppervlakken. Een deel dat helemaal binnen een ander deel ligt, ziet het
  niet. Dat is geen getal uit `parts.json`, maar het raakt bevinding 4.
