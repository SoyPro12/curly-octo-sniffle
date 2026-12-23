FIX FIRST (8 bevindingen; A1 tot A7 zijn geslaagd, twee bevindingen ziet een kijker)

# Controle A op de gebouwde arm (maatbestand v3)

Verse inspecteur, 23 dec 2026, 22:50 tot 23:10 UTC. Ik heb niets gebouwd en niets gewijzigd in `parts/`, `parts.json`, `tools/`, `kit.py`, `armkit.py` of `build.py`.

## Waartegen gemeten is

- Gebouwd uit `parts/10_schouderbasis.py`, `20_bovenarm.py`, `30_onderarm.py`, `40_hand.py`, `50_kabels.py` en `70_afwerking.py`: 180 meshobjecten, 867.306 driehoeken.
- `parts.json` is om 23:03:38 UTC vervangen door v4, een ontwerp dat nog niet gebouwd is. Al mijn runs van `tools/` zijn van voor dat moment (de laatste om 23:00:14) en lazen dus v3. Ik heb ze daarna niet opnieuw gedraaid.
- Mijn eigen metingen lezen `review/parts-v3.json` (49.306 bytes, even groot als het bestand dat ik bij de start las). De metingen die ik voor de wissel al gedaan had, heb ik tegen dat bestand herhaald: zelfde uitkomst.
- De beelden in `previews/insp/` zijn na de wissel gerenderd uit een kopie in de scratchmap met v3 als `parts.json`, via de rij van `tools/bl.py`. De bouw gaf opnieuw 867.306 driehoeken. De delen lezen maten uit `parts.json` (26 regels in de vijf scripts): wie nu `build.py` in de projectmap draait, bouwt met v4-getallen en krijgt niet meer deze arm.
- Logs: `logs/insp_assembly.log`, `insp_bot.log`, `insp_pose.log`, `insp_pols.log`, `insp_dump.log`, `insp_posex_elleboog.log`, `insp_posex_rest.log`, `insp_r.log`. Eigen meetscripts: `/tmp/claude-0/-home-user/3c151d9c-96e1-5cb0-95c6-8cb12f867010/scratchpad/arminspecteur/`.

## De zeven toetsen

| # | Oordeel | Wat het draagt |
|---|---|---|
| A1 | PASS | Vijf regels `[part] ... envelope OK` (zie onder). Grootste straal om de armas: bovenarm 0,0718 tegen 0,08, onderarm 0,0525 tegen 0,054. |
| A2 | PASS | Geteld in de scène: stroken 6, zijstangen 2 en 2, kraagbouten 8, flensbouten 8, kootjes 12, polsstangen 4. |
| A3 | PASS | `[check] sections 5; outside envelope 0; overlaps between unattached sections 0; open attachments 0; floating objects 0` |
| A4 | PASS | `[bot] 180 objecten, 0 fouten`: 174 objecten aan één bot, 6 aan twee. |
| A5 | PASS | `[pose] totaal: 0 botparen door elkaar in 0 standen` (20 standen) en `[check] pols: schoon tot minstens 55.3 graden kantelen in elke richting en bij elke rol; krapst op 37 mm tussen las_kegel_klem en 40_duimsteun; doel 55 PASS` |
| A6 | PASS | Grootste afwijking van een draaipunt: 0,14 mm (binnenwang van de ringvingerknokkel). Schouder, elleboog en pols zitten op 0,04 mm of beter. |
| A7 | PASS, met één voorbehoud | Alle zes kenmerken zijn er. De tweede polsring is 10 mm breed en leest niet als brede ring (bevinding 2). |

### A1, de regels

```
[part] 10_schouderbasis: min [-0.1218, -0.0585, -0.034] max [0.034, 0.0539, 0.115]  tris 127120  objects 23  envelope OK
[part] 20_bovenarm: min [-0.0262, -0.0533, -0.0718] max [0.3037, 0.0532, 0.043]  tris 163288  objects 55  envelope OK
[part] 30_onderarm: min [0.2572, -0.0329, -0.0359] max [0.5465, 0.052, 0.0359]  tris 248370  objects 63  envelope OK
[part] 40_hand: min [0.5382, -0.052, -0.0231] max [0.7206, 0.0532, 0.0813]  tris 192808  objects 20  envelope OK
[part] 50_kabels: min [-0.0939, -0.0379, -0.0886] max [0.5697, 0.1015, 0.0384]  tris 135720  objects 19  envelope OK
```

`assembly_check.py` toetst `r_max` niet; `kit.report` doet dat wel en ik heb het nagemeten.

### A2, geteld in de scène

Veel onderdelen zijn met `kit.join` samengevoegd, dus objecten tellen volstaat niet. Ik heb per object de losse eilanden geteld en naar hoek gegroepeerd.

| Onderdeel | Verwacht | Gemeten |
|---|---|---|
| Stroken van de kooi | 6 | 6 objecten `bovenarm_strook_*`, elk één eiland, voet op de kraag bij 92, 127, 162, 198, 233 en 268 graden |
| Zijstangen bovenarm | 2 | 2, as op r 0,0265 bij 45 en 135 graden, straal 0,0075, X 0,0615 tot 0,222 |
| Zijstangen onderarm | 2 | 2, as op r 0,0235 bij 45 en 135 graden, straal 0,0060, X 0,333 tot 0,490 |
| Bouten van de kraag | 8 | 8 op r 0,0350 bij 22,5 + 45k, kop tot X 0,0648 (17 eilanden: 7 keer ring en kop, één vleugelbout uit drie stukken) |
| Bouten van de flens | 8 | 8 objecten op r 0,0319 om c bij 22,5 + 45k, kop aan de kant van het gewricht |
| Kootjes | 12 | 12 objecten, elk aan zijn eigen bot, plus de pinkstomp aan `pinky_01_r` |
| Polsstangen | 4 | 4 eilanden, as op r 0,0210 bij 45, 135, 225 en 315 graden, straal 0,0030 |

Verder geteld en gelijk aan v3: kleine tandwiel 12 tanden, dwarsbanden 2, kruisingen in de kooi 12 (11 klinknagels en 1 zeskantbout), klinknagels klem 1 en klem 2 elk 6 op 30, 60, 120, 150, 210 en 330 graden, polsklem A 8, polsklem B 6, ringen op de naafschijf 3, boutjes op de naafschijf 6, dunne stangen 2 en 1, middenhandstangen 4, scharnieren met pen 13. Afwijkend: het grote tandwiel (bevinding 5). Op de buitenrand van de kraag zitten ook 7 stelschroeven die het maatbestand niet noemt; ze staan niet op de boutcirkel.

### A3, fijner nagemeten

`assembly_check.py` kijkt per object. Een los klinknageltje in een samengevoegd object ziet het niet. Ik heb daarom alle 927 losse eilanden tegen elkaar gemeten:

- Eén eiland raakt niets binnen 0,2 mm: het eindje van `bovenarm_ijzerdraad` (7 mm lang) hangt 0,34 mm boven de hoofdbuis. Niet te zien.
- Per bot hangt alles aan elkaar als één groep (drempel 0,6 mm).
- De 614 en 1074 driehoekparen tussen de kabels en hun buren, die het script "expected" noemt zonder te kijken, zijn per objectpaar nagegaan: het is alleen ijzerdraad om een zijstang (582), een klemmetje om de hoofdbuis (612), een klemmetje om een zijstang (430) en twee slangklemmen op hun bus (32 en 32). Geen kabel gaat door een deel van een buur.

### A4, fijner nagemeten

Twee botten hebben `A_schouderlus`, `A_ijzerdraad`, `A_tape`, `C_elleboogslang`, `E_polsdraad_270` en `E_polsdraad_134`. Het ijzerdraad en de tape zijn geen kabels, maar zitten om kabel A en moeten ermee meebuigen. `bot_check.py` kijkt alleen of er een bot staat, niet of het het juiste is. Ik heb de plaats van elk object tegen zijn bot gelegd: alle delen van 10 liggen bij de romp, van 20 voor X 0,305, van 30 tussen X 0,257 en 0,5465, en elk kootje ligt in de segmentruimte van zijn eigen bot tussen -0,009 en lengte + 0,010. Geen object zonder bot, geen object buiten een collectie behalve de root.

### A5, fijner nagemeten

De standaardrun toetst minder dan v3 belooft: de pols zijwaarts tot 20 graden (beloofd: 55 in elke richting) en de schouder in vijf losse standen (beloofd: 60 in elke richting met draai). Ik heb het hele beloofde bereik zelf gemeten, met dezelfde methode:

- Elleboog: 0 tot 125 in stappen van 5 schoon. Ook 126 en 127 schoon; vanaf 128 raakt `klem_2_ring` `bovenarm_klem_1`. De marge boven de grens is dus 2 graden.
- Schouder: zwaai 30, 45 en 60 graden in twaalf richtingen, elk met draai -60, 0 en +60: 108 standen, alle schoon.
- Pols: kantelen 50, 55 en 56 graden in twaalf richtingen bij rol -60, -30, 0, 30 en 60: alle 180 standen schoon. Bij 58 graden botst de duimsteun op de polskegel in 2 van de 60 cellen, zoals v3 zegt. Kantelen 55 met vuist, open hand en duim 60/60/60: 3 keer 36 standen schoon.
- Vingers: elke vinger apart in vuist, greep en open terwijl de rest in rust of open staat, elk gewricht apart tot zijn grens, en de tussenstanden op een kwart, de helft en drie kwart: 68 standen, alle schoon.

### A6, de getallen

| Draaipunt | Verwacht | Gemeten |
|---|---|---|
| Schouderkogel (`10_kogel_bol`, bolfit) | (0, 0, 0) | 0,04 mm ernaast, r 0,0339 |
| Kogelpan, binnenvlak | bol r 0,0345 om (0, 0, 0) | 0,000 mm, r 0,03450 |
| Elleboogpen (`bovenarm_pen`) | door (0,2777, 0) langs Z | 0,000 mm, hoek met Z 0,000 graden, r 0,0065, Z -0,046 tot 0,040 |
| Tong: boring en buitenrand | om de pen | boring 0,000 mm, r 0,0068; rand 0,015 mm |
| Naafschijf | om de pen | 0,000 mm, r 0,0260 |
| Polskogel (`40_polskogel`, bolfit) | (0,5502, 0, 0) | 0,017 mm, r 0,01200 |
| Polskom, binnenvlak | bol r 0,0125 om (0,5502, 0, 0) | 0,000 mm, r 0,01250 |
| 13 vingerscharnieren: pen | oorsprong van het bot, langs de Z van het segment | elk 0,00 mm, kanteling 0,00 graden, r 0,0025 |
| 13 vingerscharnieren: boring in de lip | oorsprong | elk 0,00 mm |
| 13 vingerscharnieren: lip en wangen | oorsprong | lip 0,03 tot 0,07 mm, wangen hoogstens 0,14 mm (`ring_01_r`) |

Bij de binnenwang van `thumb_01_r` gaf een ruime selectie 0,41 mm. Dat komt door het ruggetje dat de bouwer tegen die wang zette; op de wang zelf (band van 0,4 mm om r 0,0095) is het 0,04 mm.

### A7, per kenmerk

| Kenmerk | Gemeten | Gezien |
|---|---|---|
| Oranje lampje op de buitenkant van de kooi | Lens op (0,006, 0,000, -0,069), richting (0,09, 0, -1,00), top op r 0,0720, 38,8 graden van k | `schouder.png`: gloeit duidelijk oranje, midden op de kooi |
| Haak boven op de schouder | Top op (-0,1182, -0,0054, 0,0013), 8,7 mm boven al het andere langs "omhoog"; ring van 12 tot 21,7 mm om het ringmidden | `schouder.png`: D-ring links |
| Naafschijf op de buitenkant van de elleboog | Z -0,0450 tot -0,0313, r 0,0260, niets van de arm ligt ervoor | `elleboog.png`: schijf met drie ringen en boutjes |
| Twee brede polsringen | A: 20 mm breed, r 33 mm. B: 10 mm breed, r 27 mm | `hand.png`, `handrug.png`: A leest als brede ring, B niet |
| Duim en drie vingers met elk drie kootjes | 4 keer 3 objecten | `hand.png`, `handrug.png` |
| Pink afgebroken | Alleen `40_pinkstomp`, 21 van 38,2 mm, met draadje; `pinky_02_r` en `pinky_03_r` dragen niets | `handrug.png`: stomp met een draadje |

## Bevindingen, het ergste eerst

### 1. De kogel van de schouder leest bijna wit (een kijker ziet dit)

- Gemeten: in `previews/insp/schouder.png` zijn de helderste vlakken tussen de stroken van de kooi lichtgrijs tot wit (0,85 op een schaal tot 1, kleurloos). Het is `10_kogel_bol`, materiaal `10_kogelstaal`: metaal 0,946, ruwheid 0,397 volgens `afwerking_meting.json`.
- Waarom: `70_afwerking.py` stelt alleen de zes soorten met een doel bij. `10_kogelstaal`, `10_las`, `10_leer`, `10_vet` en `10_draad` hebben geen doel en blijven zoals de bouwer ze maakte. De kogel spiegelt daardoor de studio, midden in een roestige kooi, in het beeld dat naast het schouderdetail van de sheet komt te liggen.
- Herstel: geef `10_kogelstaal` een doel in `70_afwerking.py` (dichter bij `staal_grijs`: ruwer en donkerder), of maak de kogel in deel 10 doffer met vet en slijtgroeven. Daarna `kleur_meting.py` opnieuw draaien.

### 2. De tweede polsring is geen brede ring meer (A7, een kijker ziet dit)

- Gemeten: `polsklem_B` loopt van X 0,512 tot 0,522 (10 mm, r 27 mm) en gaat over in de kegel. `polsklem_A` is 20 mm breed, r 33 mm.
- Gezien: in `hand.png` en `handrug.png` leest A als brede ring met uitsparingen. B en de kegel lezen samen als één kap. Het is gebouwd zoals v3 zegt, dus A7 slaagt op de letter, maar het kenmerk "twee brede polsringen" is zwak.
- Herstel: een keuze in het maatbestand. B een opstaande rand of een duidelijke schouder naar de kegel geven, of A7 herschrijven naar wat de arm nu heeft.

### 3. De lasrups op de polskegel steekt buiten het profiel en bepaalt de marge van de pols

- Gemeten: `las_kegel_klem` ligt op X 0,5230 op r 0,0259; het profiel staat daar 24,0 mm toe: 1,9 mm erbuiten. De kegel zelf houdt r 0,025 aan tot X 0,5226 (0,6 mm erbuiten). De polskom en zijn las beginnen op X 0,5315 in plaats van 0,532.
- De regel in v3 ("Niets van de onderarm komt tussen X 0.522 en X 0.532 buiten dit profiel") is dus op de letter niet gehaald. Geen script meet die regel; `pols_ruimte.py` meet de uitkomst, en die haalt het doel met 0,3 graad: 55,3 tegen 55, krapst precies bij deze las.
- Herstel: de lasrups terugnemen tot binnen het profiel of platter maken. Dat geeft marge. Anders de regel verruimen tot wat er staat.

### 4. A5 zoals het draait, meet minder dan het maatbestand belooft

- `tools/pose_check.py` toetst in de standaardrun de pols zijwaarts tot 20 graden en de schouder in vijf losse standen, zonder zwaai en draai samen. Het raster voor de pols staat achter `POLS_RASTER=1` en toetst standaard tot 50, niet 55.
- Ik heb het beloofde bereik zelf gemeten (zie A5 hierboven): alles schoon. De toets slaagt dus terecht, maar een latere wijziging kan het bereik breken zonder dat A5 rood wordt.
- Herstel: het polsraster op 55 graden en een schouderraster (60 graden, twaalf richtingen, draai -60, 0 en +60) in de standaardrun zetten. In mijn meting kostten ze samen ruim een minuut.

### 5. Het grote tandwiel heeft 17 tanden en een stomp, geen 18

- Gemeten: `10_tandwiel_groot_18` heeft 17 tanden tot r 0,024 met een steek van 20 graden, en één gat van 40,5 graden met een stomp tot r 0,0221. Het kleine tandwiel heeft er 12.
- De bouwer meldt het in zijn regel (`tanden 18 en 12 (1 afgebroken)`), maar het logboek zegt "gelijk aan `parts.json`".
- Herstel: in het maatbestand "18 plaatsen, één tand afgebroken" schrijven, of de tand terugzetten.

### 6. De tonghals is groter dan het maatbestand, en dat is niet gemeld

- Gemeten: `tonghals` loopt van X 0,2865 tot 0,312, Y -0,0159 tot 0,0160, Z -0,0196 tot 0,0196. v3 zegt X 0,29 tot 0,312 en 0,012 in Y en Z.
- Geen gevolg voor de beweging: hij blijft binnen Z 0,0215 tussen de vorkplaten en de elleboog is schoon tot 127 graden.
- Herstel: de gebouwde maten in het maatbestand zetten, of de hals terugbrengen.

### 7. Kleine maatafwijkingen die in v3 open bleven

| Waar | v3 | Gebouwd |
|---|---|---|
| Kooi, afstand tot het gewricht | 0,054 tot 0,060, klinknagels tot 0,062 | 0,0535 (lasrupsen bij de voet op de kraag) tot 0,0622 (klinknagelkoppen) |
| Hoepel B en zijn knelhuls bij de kraag | alles vanaf de kraag binnen 45 graden van +X | tot 47,1 graden, op r 0,076 tot 0,095 van het gewricht |
| Kabel A, grootste afstand tot het gewricht | 0,108 | 0,1084 (47 van 10.728 punten) |
| Kabels A en B in hun bus | 3 mm | 2,4 mm; C en D 3,0 mm, E 2,8 mm |
| Leren rand langs c | kom tot 0,105 | tot 0,1070; 2,07 mm buiten de komwand (toegestaan 2) |
| Klinknagels polsklem B | 52 + 60k | 52, 114, 175, 229, 292, 355 |

Geen ervan raakt een buur of een stand. Herstel: de gebouwde waarden in het maatbestand zetten, zoals bij de lengtes van kabel A en B al gebeurd is.

### 8. Opruimwerk

- Vijf van de zes stroken (`bovenarm_strook_90`, `_126`, `_162`, `_234`, `_270`) hebben een tweede, leeg materiaalslot. Geen driehoek gebruikt het; bij de export geeft het wel een leeg materiaal.
- Het dopje van `10_bus_N1.001` gebruikt het gedeelde `kit_rubber_oud` (448 driehoeken); `70_afwerking.py` slaat het over omdat de naam niet met een deelnummer begint. De lens gebruikt het gedeelde `kit_lamp_oranje`, door de bouwer aangepast naar 22 en 9 procent van de sterkte uit het maatbestand.
- `afwerking_meting.json` is van 22:01 UTC; `50_kabels.py` is van 22:24 en `30_onderarm.py` van 22:29. Alle 27 materialen met een doel staan in de meting, maar de gemiddelden zijn van voor de wijziging aan de pols. `40_messing_dof` is op 77 pixels gemeten. `[report] 70_afwerking: 27 materialen bijgesteld naar 6 doelen; begrensd: 40_roest_zwaar Metallic`.
- Herstel: lege slots weghalen, en `kleur_meting.py` draaien na de laatste wijziging aan een deel.

## Kabels over een gewricht (niet als fout geteld)

`pose_check.py` laat kabels met twee botten met opzet weg. Ik heb per stand de afstand tussen de twee busmonden naast de vrije lengte van de kabel gelegd.

- **Polsdraden E zijn te kort voor een deel van het schone bereik.** Vrije draad tussen de monden: 62,4 mm (68 mm min 2,8 mm in elke bus). In de bouwstand liggen de monden 48,4 en 47,6 mm uit elkaar. Bij kantelen met rol loopt dat op tot 66,0 mm (E_270, kantelen 55 in richting 30, rol +60) en 65,8 mm (E_134, kantelen 55 in richting 330, rol -60). De rechte lijn is dan al langer dan de draad, en de draad moet ook nog om de polskom. Het begint bij 40 graden kantelen met rol 60 (4 en 3 van de 60 standen), bij 55 graden zijn het er 11 van de 60 per draad. In de zes polsstanden van de standaardrun blijft het onder 55 mm. Bij het skinnen rekt de draad dus, of hij trekt strak door de kom. Herstel: de draden ongeveer 6 mm langer maken (meer lus), of de busjes op het handblok dichter bij de handas zetten.
- Kabel A (schouderlus): vrij 318 mm. De kortste weg buiten de kooi is in de bouwstand 224 mm en over 108 schouderstanden hoogstens 234 mm. Lang genoeg; de lus wordt bij het heffen wel slapper.
- Kabel C (elleboogslang): vrij 179 mm. Om de achterkant van de elleboog is bij 125 graden 154 tot 163 mm nodig. Lang genoeg.
- In de bouwstand blijft kabel A met zijn wand 13 mm of meer buiten de lamp (r 0,0857 tegen 0,072).

## Drie meldingen uit `BUILD-LOG.md` nagemeten

1. Bouwer 20, kooi "r 0.0535 tot 0.0622": klopt, ik meet 0,0535 tot 0,0622. De 0,0535 zijn lasrupsen bij de voeten op de kraag (X 0,050 en verder), de 0,0622 klinknagelkoppen. Grootste hoek met k: 70,6 graden (grens 75).
2. Bouwer 10, leren rand "ongeveer 2 mm voorbij 0.105 langs c": klopt, tot 0,1070.
3. Bouwer 50, kabel A "0,5 mm voorbij r 0.108": klopt, 0,1084.

Ook nagegaan: bouwer 30 meldde 1074 driehoekparen met de kabels "niet per paar nagekeken"; dat heb ik gedaan (zie A3), ze zijn in orde.

## Nagekeken en in orde

- Regels uit `beweging` in v3: de zones van de schouder (romp binnen r 0,050 en 36 graden van c of buiten r 0,072; kooi in de schil binnen 75 graden van k), de zijdelingse regel bij de elleboog, en "binnen 0,022 van de pols alleen kogel en steel": geen punt erbuiten. De onderarm eindigt op X 0,5465.
- Bussen: de elf bussen van 20 en 30 en de twee busjes op het handblok staan met hun voet op het punt uit het maatbestand (0,00 tot 0,07 mm), met de goede lengte en straal. De vier bussen van deel 10 liggen 0,5 tot 0,8 mm naast hun punt, gemeten op het zwaartepunt met rand en dopje erbij; N1 en N2 zijn met hun dopje 10,0 en 10,6 mm lang.
- Lamp: plaatje, ring, 12 nagels en lens op hun plaats; ring tot r 0,0690, lens tot 0,0720.
- Bron: geen `bpy.ops`, geen afbeelding en geen bestand van buiten in de vijf delen. Alleen `70_afwerking.py` leest `afwerking_meting.json`.
- Driehoeken per deel: 127.120, 163.288, 248.370, 192.808 en 135.720, elk onder 400.000.

## Niet gedaan

- Niets gelezen in `review/blind/`, `review/keys/` of `out/`.
- Geen toets tegen v4. De controles van `tools/` niet opnieuw gedraaid na de wissel.
- De emissie van de lamp is alleen in de bron en in het beeld bekeken, niet als getal uit de scène gelezen.
- Kabels zijn niet in een stand vervormd: dat kan pas na het skinnen. De uitspraak over E is een rekensom op de busmonden.
