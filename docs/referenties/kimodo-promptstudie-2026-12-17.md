# Kimodo-promptstudie van 17 dec 2026

De meting achter de [richtlijn voor Kimodo-prompts](kimodo-prompting.md). Alle 55 gevallen uit het testplan zijn gegenereerd en gemeten, plus 8 vervolggevallen (P13 tot P15) die uit de eerste resultaten volgden. Samen 63 generaties en 70 versies.

## Opzet

- Machine: de desktop van Jonas, RTX 3090 (24 GB), 16 GB werkgeheugen, UE 5.9, project `RobotRoguelite`.
- Model: `nvidia/Kimodo-SOMA-RP-v1.1` met de tekstencoder LLM2Vec op Llama 3 in 4 bit (NF4), voor deze proef op de videokaart.
- Generatie: zoekkwaliteit `LowCfg` (20 stappen, guidance aan met gewicht 2,0, nabewerking aan), seed 777, 3 seconden tenzij anders vermeld, één versie tenzij anders vermeld.
- Personage: de mesh van `BP_ThirdPersonCharacter`. De sequences stonden onder `/Temp` en zijn niet bewaard.
- Meting: `Tools/EditorScripts/kimodo_promptstudie.py` met de gevallen in `kimodo_promptstudie_gevallen.json`. De snelheden zijn die van de hand tegenover de root, dus zonder de verplaatsing van het hele lichaam.

Twee kanttekeningen. De cijfers komen van 20 stappen; op `High` (100 stappen) liggen de snelheden hoger. De zin van P0 haalde in de proef van 16 dec 440 cm/s op `High` en hier 346 cm/s op `LowCfg`. Vergelijk dus binnen deze tabel en niet met de proef. Verder zijn de animaties alleen gemeten en niet bekeken. Of een slag er goed uitziet, moet nog iemand in de editor beoordelen.

## Wat de cijfers zeggen

P0, herhaalbaarheid. Dezelfde invoer twee keer genereren gaf exact dezelfde cijfers. Een tweede poging met dezelfde zin en seed levert dus niets nieuws op.

P1, begin- en eindhouding. "in a fighting stance" laat de snelheid gelijk (339 tot 364 cm/s tegen 353 zonder) en verandert het verloop. De slag zet 0,1 s eerder in (aanzet op 0,20 tot 0,23 s tegen 0,33 s), de heupen draaien voor de hand op haar snelst is (+0,07 s tegen -0,27 s zonder houding) en het lichaam draait verder mee (56 tot 60 graden tegen 39). Een eindhouding erbij ("and returns to a fighting stance", P1c) voegt daar niets meetbaars aan toe.

P2 en P3, woorden voor snelheid. Geen bijwoord maakt een stoot sneller: quickly 315, swiftly 318, aggressively 364, ruthlessly 324, abruptly 362 cm/s, tegen 353 zonder bijwoord. "An angry person" gaf 364. De verschillen vallen binnen wat een andere seed al geeft (P7).

P4, gewicht op de tekst. `CfgTextWeight` 3,5 gaf 354 cm/s, 5,0 gaf 390 (10 procent meer) en meer draai van het lichaam (72 graden). Beide zetten er wel een of twee stappen bij.

P5, duur. 2 seconden geeft dezelfde slag als 3 (piek op 0,40 s). Bij 4 seconden wacht het personage: de piek komt pas op 1,40 s.

P6, een stap en dan een slag. In één zin met "and then": 52 tot 59 cm vooruit, de slag op 1,0 s en wat trager (269 tot 283 cm/s). Met twee beschrijvingen en een sleutel op 2 s liep het personage 5 meter en verdween de stoot.

P7, acht versies van dezelfde zin. Vijf gaven een bruikbare linkse stoot (238 tot 351 cm/s), twee sloegen met de rechterhand en één deed niets (3 cm/s). Versie 0 is gelijk aan P1c. De spreiding tussen versies is groter dan het verschil tussen bijwoorden: kiezen uit versies levert meer op dan sleutelen aan het bijwoord.

P8, reacties, val, gang en trap. Neervallen (P8b) werkt: het bekken komt op 1 cm, 117 cm achteruit. Opstaan (P8c) is in 3 seconden maar half af: het bekken eindigt op 49 cm. De gang van een gewonde (P8d) gaat 220 cm in 6 stappen, de vermoeide gang (P8e) 94 cm in 3 stappen, beide zonder waarschuwing voor glijden. Ontwijken naar achter (P8f) gaat 55 cm terug in 3 stappen. De trap (P8g) haalt 466 cm/s met de rechtervoet tot 87 cm hoog en 93 cm ver, maar pas op 1,43 s. De aanval van ver (P8h) rent 568 cm, springt ongeveer 40 cm op en slaat 382 cm/s. De gevechtshouding (P8i) blijft rustig. Geraakt worden op de schouder (P8a) gaf alleen een kleine beweging ter plaatse, zonder stap achteruit.

P9, de vechtreferentie. Lukt: bukken en opstaan (V2, het bekken zakt 35 cm), opspringen en neerkomen in een uitval (V3, ongeveer 21 cm hoog), de armzwaai uit een lage uitval (V4, het bekken blijft laag, 366 cm/s), laag wegdraaien (V6, 182 graden en weer rechtop), de handstraal die blijft staan (V7, 473 cm/s op 0,23 s, de snelste slag van de studie), de volle draai (V8, twee keer rond) en de slag van boven (V9, 372 cm/s). Half: de hoek met stap (V1, 44 cm vooruit maar de linkerhand beweegt harder dan de slaande rechter). Mislukt: het blok met de onderarm (V5), want de handen staan al op hoofdhoogte en er komt geen stap achteruit.

P10, de handstraal-referentie. Lukt: de draai over de schouder (H4, een volle draai, al is de straal opzij traag), naar voren rennen en op de knieën vallen (H6), hurken met een hand op de grond en opkomen (H9), de armen gekruist en dan opzij (H10, 370 cm/s), en de drie reacties: R1 buigt voorover (het hoofd zakt tot 129 cm) en gaat 80 cm terug, R2 valt na een draai, R3 valt 106 cm achteruit op de rug. Half: de Gut Strike (H1, 276 cm/s en de heupen eerst, maar zonder de stap vooruit), de dubbele handpalm (H5, zonder lage uitval), de sprong achteruit (H11, 102 cm terug zonder hoogte). Mislukt: H2 (blijft gehurkt zonder slag), H3 (blijft gehurkt), H7 (rent 9 meter zonder sprong of draai) en H8 (geen draai, trage slag).

P11 en P13, twee slagen na elkaar. In één zin komen de twee slagen zonder terugkeer naar de rusthouding: de rechter vertrekt terwijl de linker nog terugkomt. Met twee beschrijvingen en een sleutel op 1,5 s keert de hand tussen de slagen terug tot op 2 cm van haar beginstand en staat bijna stil, en dat is precies de idle die Jonas niet wil. In 3 seconden wacht het personage eerst 1,2 s; in 2 seconden met gevechtshouding (P13b) komt de linkse op 0,43 s en de rechtse hoek op 0,87 s met 413 cm/s, de snelste stoot van de studie. Drie slagen in één zin (P13c) valt uiteen: 7 stappen en 90 cm vooruit.

P12 en P14, ontwijken en dan tegenaanval. In één zin met "dodges" (P12a) komt er geen ontwijking. Met twee beschrijvingen (P12b) komt de ontwijking (54 cm naar links) maar geen slag. "leans to the left" (P14a) geeft geen zijwaartse beweging; "crouches to avoid a hit" (P14b) zakt 11 cm met een trage hoek. "steps to the left and then throws a hook punch" (P14c) werkt het best: het bekken gaat 36 cm naar links en de hoek komt met 326 cm/s op 1,8 s, maar het personage zet ook 70 cm vooruit in 4 stappen.

P15, de handstraal vanuit gevechtshouding. "A person in a fighting stance aggressively thrusts their right arm forward with an open palm." haalt 456 cm/s op 0,23 s met een aanzet op 0,07 s. Dezelfde zin met de linkerarm en "holds it there" haalde 275.

## Machine en tijden

- De download van de gewichten (1,1 GB voor het model en 17,5 GB voor de tekstencoder) duurde ongeveer 40 minuten.
- Met de tekstencoder op de CPU (de standaard) crashte het werkproces bij het eerste laden, met 1 tot 3 GB werkgeheugen vrij. Met de tekstencoder op de videokaart duurde het eerste laden 3,6 minuten en bleef er ongeveer 7 GB werkgeheugen vrij.
- Een generatie op `LowCfg` duurde 0,8 tot 3 seconden, ook met een nieuwe zin. Alle 63 samen ongeveer twee minuten.
- Na de proef staat `TextEncoderPlacement` weer op `Cpu`. Op deze desktop moet hij voor een volgende reeks opnieuw op `Gpu`, en dat is een gebruikersinstelling die Jonas toestaat.

## Meetwaarden per versie

Piek is de hoogste snelheid van de snelste hand. Aanzet is het moment waarop die hand 20 procent van haar piek haalt. Reik is hoe ver de hand voor de root komt. Heupen eerst is de tijd tussen de snelste draai van de heupen en de piek van de hand; positief betekent dat de heupen eerst gaan. Snap is de piek gedeeld door de gemiddelde snelheid van die hand. Vooruit en opzij zijn de verplaatsing van de root, met opzij positief naar rechts.

| Nr | Duur | Hand | Piek (cm/s) | Piek op (s) | Aanzet (s) | Reik (cm) | Bekken laagst tot hoogst (cm) | Vooruit, opzij (cm) | Grootste draai (graden) | Heupen eerst (s) | Snap | Stappen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0a | 3 s | links | 346 | 0,47 | 0,33 | 76 | 89 tot 93 | -1, -3 | 39 | 0,03 | 9,3 | 0 |
| P0b | 3 s | links | 346 | 0,47 | 0,33 | 76 | 89 tot 93 | -1, -3 | 39 | 0,03 | 9,3 | 0 |
| P1a | 3 s | links | 353 | 0,47 | 0,33 | 76 | 88 tot 93 | -1, -2 | 39 | -0,27 | 9,3 | 0 |
| P1b | 3 s | links | 364 | 0,40 | 0,23 | 67 | 92 tot 94 | -1, -0 | 56 | 0,07 | 8,3 | 0 |
| P1c | 3 s | links | 339 | 0,37 | 0,20 | 66 | 92 tot 94 | -1, -0 | 60 | 0,07 | 7,8 | 0 |
| P2a | 3 s | links | 315 | 0,43 | 0,30 | 74 | 87 tot 92 | -1, -3 | 37 | -0,30 | 9,4 | 0 |
| P2b | 3 s | links | 318 | 0,43 | 0,30 | 74 | 87 tot 93 | -1, -3 | 37 | -0,30 | 9,4 | 0 |
| P2c | 3 s | links | 364 | 0,47 | 0,33 | 77 | 87 tot 92 | -1, -3 | 40 | -0,27 | 9,8 | 0 |
| P2d | 3 s | links | 324 | 0,47 | 0,33 | 73 | 88 tot 93 | -1, -3 | 40 | -0,27 | 9,2 | 0 |
| P3a | 3 s | links | 364 | 0,47 | 0,33 | 78 | 86 tot 92 | -2, -3 | 47 | -0,27 | 8,8 | 0 |
| P4a | 3 s | links | 354 | 0,37 | 0,17 | 62 | 92 tot 94 | -1, 0 | 72 | 0,03 | 7,9 | 2 |
| P4b | 3 s | links | 390 | 0,37 | 0,20 | 65 | 90 tot 93 | -3, -1 | 72 | 0,07 | 8,3 | 1 |
| P5a | 2 s | links | 336 | 0,40 | 0,23 | 70 | 92 tot 94 | -3, -1 | 53 | 0,10 | 5,5 | 0 |
| P5b | 4 s | links | 342 | 1,40 | 1,27 | 66 | 89 tot 93 | -1, -0 | 55 | 0,07 | 12,0 | 0 |
| P6a | 3 s | links | 269 | 1,00 | 0,70 | 61 | 86 tot 95 | 52, -21 | 26 | 0,03 | 7,9 | 2 |
| P6b | 4 s | links | 283 | 1,03 | 0,90 | 62 | 83 tot 93 | 59, -21 | 31 | 0,03 | 9,2 | 2 |
| P6c | 4 s | rechts | 204 | 2,13 | 1,90 | 29 | 88 tot 98 | 500, -4 | 8 | -1,30 | 4,8 | 7 |
| P7 versie 0 | 3 s | links | 339 | 0,37 | 0,20 | 66 | 92 tot 94 | -1, -0 | 60 | 0,07 | 7,8 | 0 |
| P7 versie 1 | 3 s | links | 238 | 0,40 | 0,23 | 64 | 91 tot 95 | 0, 1 | 63 | -0,30 | 6,9 | 2 |
| P7 versie 2 | 3 s | links | 325 | 1,53 | 1,40 | 63 | 93 tot 94 | -1, 1 | 34 | 0,10 | 8,6 | 0 |
| P7 versie 3 | 3 s | rechts | 217 | 1,50 | 1,33 | 59 | 91 tot 94 | -1, 1 | 42 | -0,03 | 5,4 | 0 |
| P7 versie 4 | 3 s | links | 292 | 0,37 | 0,20 | 65 | 91 tot 93 | -0, 0 | 43 | -0,37 | 7,8 | 0 |
| P7 versie 5 | 3 s | links | 351 | 0,90 | 0,73 | 64 | 92 tot 94 | -1, -0 | 60 | 0,07 | 8,9 | 0 |
| P7 versie 6 | 3 s | rechts | 3 | 2,97 | 2,40 | 26 | 94 tot 94 | -0, -0 | 1 | 1,20 | 2,1 | 0 |
| P7 versie 7 | 3 s | links | 284 | 0,73 | 0,53 | 57 | 93 tot 95 | 1, 1 | 51 | 0,07 | 8,0 | 2 |
| P8a | 3 s | rechts | 168 | 0,43 | 0,07 | 13 | 96 tot 97 | -1, -1 | 14 | 0,17 | 4,2 | 0 |
| P8b | 3 s | links | 240 | 1,57 | 1,20 | 30 | 1 tot 98 | -117, 10 | 160 | 0,17 | 4,0 | 4 |
| P8c | 3 s | rechts | 170 | 0,43 | 0,17 | 67 | 7 tot 50 | -92, -15 | 146 | -0,67 | 5,4 | 0 |
| P8d | 3 s | links | 79 | 0,43 | 0,17 | 21 | 93 tot 98 | 220, -20 | 8 | -1,60 | 2,3 | 6 |
| P8e | 3 s | links | 32 | 0,33 | 0,00 | 15 | 96 tot 97 | 94, 4 | 13 | -1,53 | 2,2 | 3 |
| P8f | 3 s | rechts | 145 | 0,43 | 0,27 | 52 | 87 tot 93 | -55, -21 | 10 | -0,13 | 5,8 | 3 |
| P8g | 3 s | rechts | 126 | 1,40 | 0,83 | 27 | 90 tot 97 | 43, -21 | 21 | -0,73 | 3,3 | 3 |
| P8h | 3 s | rechts | 382 | 0,80 | 0,67 | 49 | 72 tot 135 | 568, -41 | 25 | -0,07 | 2,5 | 5 |
| P8i | 3 s | links | 47 | 0,00 | 0,00 | 44 | 91 tot 92 | -2, -3 | 9 | -0,20 | 8,4 | 0 |
| V1 | 3 s | links | 360 | 1,07 | 0,93 | 39 | 82 tot 93 | 44, -30 | 35 | 0,33 | 6,5 | 2 |
| V2 | 3 s | rechts | 238 | 0,50 | 0,23 | 63 | 56 tot 92 | -2, -2 | 10 | -0,77 | 4,0 | 0 |
| V3 | 3 s | rechts | 358 | 1,53 | 1,30 | 36 | 79 tot 119 | -0, -4 | 18 | -0,33 | 4,0 | 5 |
| V4 | 3 s | rechts | 366 | 0,43 | 0,27 | 35 | 72 tot 78 | -3, -6 | 9 | -0,03 | 7,9 | 0 |
| V5 | 3 s | links | 102 | 0,47 | 0,30 | 41 | 93 tot 96 | -2, -2 | 24 | -0,23 | 6,5 | 0 |
| V6 | 3 s | rechts | 292 | 0,43 | 0,17 | 51 | 59 tot 90 | 53, -65 | 182 | -0,37 | 5,3 | 3 |
| V7 | 3 s | rechts | 473 | 0,23 | 0,07 | 51 | 97 tot 98 | -0, -1 | 25 | -0,17 | 6,6 | 0 |
| V8 | 3 s | rechts | 425 | 1,53 | 0,57 | 47 | 97 tot 100 | 3, 2 | 726 | -0,50 | 2,4 | 7 |
| V9 | 3 s | rechts | 372 | 0,23 | 0,00 | 32 | 97 tot 97 | 0, -1 | 5 | -2,37 | 4,0 | 0 |
| H1 | 3 s | rechts | 276 | 0,77 | 0,63 | 47 | 92 tot 94 | -2, -1 | 46 | 0,07 | 8,9 | 0 |
| H2 | 3 s | rechts | 47 | 1,73 | 1,00 | 57 | 49 tot 69 | -0, -1 | 6 | 0,30 | 3,4 | 0 |
| H3 | 3 s | rechts | 243 | 0,43 | 0,20 | 93 | 54 tot 57 | -2, -1 | 1 | 0,37 | 6,9 | 0 |
| H4 | 3 s | rechts | 204 | 1,57 | 0,43 | 27 | 95 tot 98 | -2, -14 | 363 | 0,80 | 2,3 | 5 |
| H5 | 3 s | rechts | 302 | 0,43 | 0,00 | 38 | 95 tot 100 | -0, -4 | 12 | -1,57 | 4,6 | 1 |
| H6 | 3 s | rechts | 299 | 0,47 | 0,07 | 27 | 48 tot 97 | 338, -22 | 20 | -0,37 | 2,8 | 4 |
| H7 | 3 s | rechts | 360 | 0,43 | 0,10 | 47 | 75 tot 97 | 922, -121 | 33 | -0,80 | 2,7 | 10 |
| H8 | 3 s | rechts | 172 | 1,40 | 1,23 | 50 | 87 tot 93 | -1, -1 | 53 | -0,43 | 4,5 | 0 |
| H9 | 3 s | rechts | 289 | 0,43 | 0,13 | 95 | 65 tot 98 | 6, -2 | 14 | -0,03 | 4,9 | 0 |
| H10 | 3 s | rechts | 370 | 0,33 | 0,00 | 38 | 94 tot 97 | 2, -2 | 6 | 0,17 | 9,6 | 0 |
| H11 | 3 s | rechts | 275 | 0,43 | 0,33 | 54 | 77 tot 86 | -102, -26 | 10 | -0,20 | 6,2 | 3 |
| R1 | 3 s | rechts | 258 | 0,40 | 0,23 | 62 | 89 tot 95 | -80, -27 | 11 | -0,13 | 5,9 | 3 |
| R2 | 3 s | links | 487 | 1,53 | 1,10 | 48 | 0 tot 90 | -63, -19 | 160 | 0,07 | 7,3 | 5 |
| R3 | 3 s | rechts | 294 | 1,53 | 1,17 | 22 | 1 tot 94 | -106, 15 | 156 | 0,13 | 5,1 | 4 |
| P2e | 3 s | links | 362 | 0,47 | 0,33 | 76 | 88 tot 92 | -1, -3 | 38 | -0,27 | 10,0 | 0 |
| P11a | 3 s | rechts | 323 | 1,90 | 1,20 | 38 | 89 tot 94 | -1, 1 | 54 | 0,17 | 4,2 | 3 |
| P11b | 3 s | rechts | 371 | 1,93 | 1,80 | 55 | 87 tot 93 | -2, 1 | 54 | 0,07 | 5,3 | 2 |
| P12a | 4 s | rechts | 197 | 1,33 | 0,97 | 48 | 90 tot 92 | -1, -0 | 43 | 0,20 | 7,5 | 0 |
| P12b | 4 s | rechts | 146 | 0,83 | 0,23 | 55 | 78 tot 92 | -4, -54 | 23 | 0,10 | 3,6 | 2 |
| P13a | 3 s | rechts | 397 | 1,80 | 1,23 | 40 | 89 tot 94 | -0, 2 | 53 | 0,10 | 5,2 | 3 |
| P13b | 2 s | rechts | 413 | 0,87 | 0,37 | 50 | 91 tot 95 | -3, 0 | 62 | 0,13 | 3,4 | 0 |
| P13c | 3 s | links | 320 | 0,47 | 0,30 | 64 | 78 tot 91 | 90, -72 | 54 | -1,43 | 2,4 | 7 |
| P14a | 3 s | rechts | 360 | 1,77 | 1,43 | 47 | 92 tot 96 | -0, -2 | 34 | 0,07 | 6,6 | 0 |
| P14b | 3 s | rechts | 169 | 1,37 | 1,17 | 30 | 84 tot 95 | -1, -2 | 78 | -0,47 | 4,1 | 0 |
| P14c | 3 s | rechts | 326 | 1,80 | 1,17 | 36 | 82 tot 92 | 70, -32 | 48 | 0,07 | 4,7 | 4 |
| P15a | 3 s | rechts | 456 | 0,23 | 0,07 | 48 | 97 tot 98 | -0, -1 | 28 | -0,17 | 6,4 | 0 |
| P15b | 3 s | links | 275 | 0,27 | 0,03 | 56 | 97 tot 98 | -0, -0 | 46 | -0,03 | 4,2 | 0 |

## Zinnen

| Nr | Zin | Opmerking |
|---|---|---|
| P0a | A person punches hard with the left fist. |  |
| P0b | A person punches hard with the left fist. | tweede keer |
| P1a | A person throws a straight punch with their left arm. |  |
| P1b | A person in a fighting stance throws a straight punch with their left arm. |  |
| P1c | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. |  |
| P2a | A person quickly throws a straight punch with their left arm. |  |
| P2b | A person swiftly throws a straight punch with their left arm. |  |
| P2c | A person aggressively throws a straight punch with their left arm. |  |
| P2d | A person ruthlessly throws a straight punch with their left arm. |  |
| P3a | An angry person throws a straight punch with their left arm. |  |
| P4a | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. | CfgTextWeight 3,5 |
| P4b | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. | CfgTextWeight 5,0 |
| P5a | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. |  |
| P5b | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. |  |
| P6a | A person steps forward and then throws a straight punch with their left arm. |  |
| P6b | A person steps forward and then throws a straight punch with their left arm. |  |
| P6c | A person steps forward. / A person throws a straight punch with their left arm. (sleutel op 2,0 s) |  |
| P7 | A person in a fighting stance quickly throws a straight punch with their left arm and returns to a fighting stance. | 8 versies |
| P8a | A person gets hit on the right shoulder and staggers back. |  |
| P8b | A person standing upright suddenly collapses backward and lands on their back. |  |
| P8c | A person lying flat on the ground slowly stands up. |  |
| P8d | An injured person slowly walks forward with a limp, dragging their right leg. |  |
| P8e | A tired person walks forward unsteadily with an uneven gait at a slow pace. |  |
| P8f | A person standing in a combat stance quickly dodges backward and stands in a combat stance again. |  |
| P8g | A person in a fighting stance quickly kicks forward with their right leg and stands in a fighting stance again. |  |
| P8h | A person runs forward, jumps and quickly delivers a punch with their right arm in the air. |  |
| P8i | A person stands in a fighting stance, shifting their weight from one foot to the other. |  |
| V1 | A person in a fighting stance steps forward and aggressively throws a hook punch with their right arm, turning their whole body to the left. |  |
| V2 | A person in a fighting stance quickly drops into a crouching stance and then stands back up. |  |
| V3 | A person in a crouching stance jumps straight up and lands in a forward lunge, swinging their right arm downward. |  |
| V4 | A person in a forward lunge quickly swings their right arm out to the right side. |  |
| V5 | A person quickly raises their left forearm in front of their face and staggers back. |  |
| V6 | A person in a crouching stance quickly spins over their left shoulder and stands up in a fighting stance. |  |
| V7 | A person in a wide stance aggressively thrusts their right arm forward with an open palm and holds it there. |  |
| V8 | A person raises their arms out to the sides and quickly spins around in a circular motion. |  |
| V9 | A person raises their right arm overhead and forcefully swings it down in front of them. |  |
| H1 | A person in a fighting stance steps forward and aggressively thrusts their right arm forward with an open palm, then quickly pulls it back. |  |
| H2 | A person quickly crouches, then steps into a forward lunge and thrusts their right arm forward, turning their whole body to the left. |  |
| H3 | A person quickly drops into a crouching stance and then rises, thrusting their right arm upward in front of them. |  |
| H4 | A person quickly spins over their left shoulder and ends in a wide stance, thrusting their right arm out to the right side. |  |
| H5 | A person steps into a forward lunge and forcefully thrusts both arms forward with open palms. |  |
| H6 | A person runs forward, drops to their knees and then thrusts their right arm upward. |  |
| H7 | A person runs forward, jumps in the air, spins, and lands in a crouching stance. |  |
| H8 | A person quickly spins their body to avoid a hit and then thrusts their right arm out to the right side. |  |
| H9 | A person crouches down with one hand on the ground and then quickly stands up, thrusting their right arm upward. |  |
| H10 | A person crosses their arms in front of their chest, then quickly thrusts both arms out to the sides in a wide stance. |  |
| H11 | A person quickly jumps backward while thrusting both arms forward and lands in a crouching stance. |  |
| R1 | A person gets hit in the stomach, bends forward and staggers back. |  |
| R2 | A person in a fighting stance jumps in the air, spins, and falls down. |  |
| R3 | A person gets hit hard, stumbles backward and falls on their back. |  |
| P2e | A person abruptly throws a straight punch with their left arm. |  |
| P11a | A person throws a straight punch with their left arm and then a hook punch with their right arm. |  |
| P11b | A person throws a straight punch with their left arm. / A person throws a hook punch with their right arm. (sleutel op 1,5 s) |  |
| P12a | A person standing in a combat stance quickly dodges to the left and then throws a hook punch with their right arm. |  |
| P12b | A person standing in a combat stance quickly dodges to the left. / A person throws a hook punch with their right arm. (sleutel op 2,0 s) |  |
| P13a | A person in a fighting stance throws a straight punch with their left arm and then a hook punch with their right arm. |  |
| P13b | A person in a fighting stance throws a straight punch with their left arm and then a hook punch with their right arm. |  |
| P13c | A person in a fighting stance throws a straight punch with their left arm, a hook punch with their right arm and then another straight punch with their left arm. |  |
| P14a | A person in a fighting stance quickly leans to the left and then throws a hook punch with their right arm. |  |
| P14b | A person in a fighting stance quickly crouches to avoid a hit and then throws a hook punch with their right arm. |  |
| P14c | A person in a fighting stance quickly steps to the left and then throws a hook punch with their right arm. |  |
| P15a | A person in a fighting stance aggressively thrusts their right arm forward with an open palm. |  |
| P15b | A person in a fighting stance aggressively thrusts their left arm forward with an open palm and holds it there. |  |
