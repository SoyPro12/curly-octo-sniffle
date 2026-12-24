# Silhouet v6: het grijze model tegen de sheet

24 dec 2026. Model: `parts/90_blockout.py` (alle maten in `MATEN`). Beelden en meting: `tools/blockout_beelden.py`. Beelden: `previews/blockout_v6/`.

## Hoe er gemeten is

- **Stand.** Ongeveer twintig punten (raam, banden, pols, knokkels, vingertoppen) zijn op beide armbeelden afgelezen. Een kleinstekwadratenfit zocht daarna de ene stand van Manny's skelet die op beide beelden past. Dat lukt: de zijkant en de voorkant van de sheet tonen ongeveer dezelfde arm in dezelfde stand.
- **Schaal.** Volgt uit die fit: 0,597 mm per pixel op `sheet_arm_zij`, 0,654 op `sheet_arm_voor`, ongeveer 0,34 op `sheet_schouder` en 0,22 op `sheet_hand`. De brief nam 0,62 voor beide armbeelden. De twee beelden schelen onderling 9 procent.
- **Sheet.** Met de hand afgelezen op een raster, loodrecht op de as van de arm. Leesfout 5 px, dus 3 mm.
- **Blockout en v5.** Automatisch uit de maskers, loodrecht op de armas, met gaten tot 8 mm overbrugd. Voor v5 de maskers van `previews/keur/ronde3`. Kabels tellen bij de blockout niet mee, bij v5 de koperen wel. De v5-beelden hebben een andere stand en kijkrichting: gebruik die kolommen als orde van grootte.

## Breedte per station (mm, zij / voor)

| Station | Sheet | v5 | Blockout | Oordeel |
|---|---|---|---|---|
| Schouderkast, midden | 75 / 77 | 108 / 98 (met lus) | 83 / 75 | zij 8 te breed: de kogel van 68 mm moet erin |
| Basisraam | 70 / 77 | 106 / 85 (kraag, met lus) | 78 / 75 | zij 8 te breed |
| Hoogte van de kast | 109 tot 112 | n.v.t. (kooi en kraag) | 114 | klopt |
| Lamp, lens / rand | 21 tot 24 / 29 tot 32 | 12 / 19 | 20 / 30 | klopt |
| Bundel bovenarm | 52 / 55 | 58 / 49 | 44 / 45 | 8 tot 10 te smal: de sheet heeft nog een koperen stang aan de voorkant |
| Band 1 (hoogte) | 67 / 65 (18 tot 21) | 79 / 68 (26) | 66 / 62 (20) | klopt |
| Elleboog, over de naafschijf | niet te vergelijken | 56 / 86 | 58 / 90 | ongewijzigd ontwerp, in vooraanzicht breder dan de sheet |
| Band 2 (hoogte) | 82 / 90 (27 tot 29) | 79 / 70 (30) | 85 / 88 (32) | klopt |
| Onderarm onder band 2 | 54 / 65 | 52 / 70 | 40 / 51, halverwege 53 / 48 | 14 te smal, halverwege goed in zij |
| Band 3 (hoogte) | 62 / 62 (21 tot 26) | 58 / 74 (9) | 51 / 62 (26) | zij 11 te smal |
| Onderarm net boven de pols | 48 / 54 | 67 / 68 (polsklem A) | 32 / 35 | 16 tot 19 te smal, zie onder |
| Polsringen (handdetail) | 44 tot 45, tussenruimte 28 | 66 en 54, daarna een kegel | 44, tussenruimte 30 | klopt |
| Pols met pinkknokkel | 72 / 85 | 68 / 66 | 65 / 72 | 7 tot 13 te smal |
| Vinger: schacht / knokkel | 8 tot 10 / 15 tot 19 | 8,8 / 13 | 8,8 / 13,6 | schacht klopt, knokkel aan de lage kant |

## Plaats langs de arm: waar het skelet wint

| Punt | Op de sheet tegenover ons | Waarom het niet kan |
|---|---|---|
| Band 1 | 15 tot 23 mm lager | op X 0,226 begint het brugblok van de vork, en lager is de buigkantregel strenger |
| Band 2 | 23 tot 25 mm hoger, bijna op het gewricht | binnen 55 mm van de elleboog mag de onderarm maar 43 mm breed zijn (tussen de vorkplaten) |
| Eerste rij knokkels | 31 tot 35 mm hoger | Manny's middenhand is 95 mm van pols tot knokkel, op de sheet ongeveer 60. Het vaste lid uit ring B is dus langer dan geschilderd |
| Vingertoppen | hoogstens 8 mm verschil | geen probleem: de kortere kootjes van Manny heffen de langere middenhand op |
| Buitenvlak van de kast | 30 mm (boven) tot 10 mm (onder) dichter bij de as | de kogel (r 34) zit ertussen. De plaat helt daarom: over de kogel op Z -42,5, bij het raam op -35,5 |

Bovenarm en onderarm hebben op de sheet dus een andere verhouding dan ons skelet: haar elleboog ligt hoger.

## Eindtabel voor parts.json v6 (mm, bouwruimte)

| Onderdeel | Maat |
|---|---|
| Basisraam | X 88 tot 104, Y -31 tot 40, Z -31 tot 31,5, plaat 4,5 dik |
| Lampplaat | X 24 tot 96, Y -30 tot 30, 4,5 dik, hellend: buitenvlak Z -42,5 boven, -35,5 onder |
| Balken van de kast | 14 breed, 4 dik; zijvlak op Y plus en min 40,5; bovenrand X -10; de bovenste 28 mm versmald tot 9 |
| Schuine binnenbalken | van het raam naar een knik op X 48, Z 19, dan terug naar de buitenrand op X 24, Z -30. Niets van de kast verder naar binnen boven X 45 |
| Lamp | midden X 62, Y -4; lens r 10, rand r 15 en 4 hoog, lens 3 verzonken |
| Binnenplaat (was kraag) | X 50 tot 60, r 30 om (Y 6, Z 2), met twee stroken aan het raam |
| Buizen A, B, C | as en straal zoals v5, X 55 tot 236 |
| Dunne stang | één, r 3, op Y -18, Z 9,5, X 60 tot 205 |
| Band 1 | X 202 tot 222, 3 vrij van de bundel, 4 dik: Y -27,9 tot 36,5, Z -27 tot 30; oren 7 achter en buiten |
| Vork, pen, naafschijf, moer, tong, tonghals | ongewijzigd |
| Onderarmbuis 1 | r 9,5, as van (0, 0) op X 310 naar (-6,5, 0) op X 516 |
| Onderarmbuis 2 | r 8, as van (29, -10) op X 333 naar (19, -8,5) op X 478; daarna stang r 5 naar (11,5, -5) op X 516 |
| Onderarmbuis 3 | r 6, as van (6, 27) op X 333 naar (6, 19) op X 478; daarna stang r 4,5 naar (7, 11) op X 516 |
| Kromme stang | r 3, van band 2 naar band 3 over (X 390, Y -24, Z -9) |
| Band 2 | X 333 tot 365, 4 dik: Y -25,5 tot 50, Z -39 tot 40; oren 6 achter en buiten |
| Band 3 | X 452 tot 478, 4 dik: Y -21,5 tot 35,7, Z -23,7 tot 33,4; één oor van 5, buiten |
| Polsring A | X 512 tot 532, r 18 tot 22 (brief: 520 tot 538) |
| Polskom | X 532 tot 546,5, r 15,5, donker |
| Polsring B | hand, x 12 tot 32, r 18 tot 22, midden y -4, z -2 (weg van de duim) |
| Eerste vingerleden | vanaf x 33 op ring B, knokkelschijf r 6,5, schacht r 4,4, tot de knokkels van Manny |
| Kootjes, duim, duimsteun | ongewijzigd; de duimsteun vertrekt van ring B |
| Pinkstomp | knokkel r 10,5 naast ring B op x 24, y -11, z -39, met een stompje van 20; hangt aan `hand_r` |
| Hoepel A | r 3,5, 266 lang, helemaal aan `upperarm_r`, van de bovenrand van de kast naar band 1, verste punt 84 van de armas |
| Slang C | r 4,5, 290 lang, van de binnenkant van het brugblok (X 233) naar band 3 (X 464), verste punt 94 van de armas |
| Kabel F | r 3,5, 235 lang, van band 2 naar polsring A, verste punt 97 van de armas |

De punten van de drie kabels staan in `MATEN`.

## Afwijkingen van de brief

1. **Kast 82 bij 74 in plaats van 85 bij 70.** Uit drie aanzichten samen volgt dat de kast op de sheet nog kleiner is, ongeveer 55 bij 51. De brief las telkens een schuin aanzicht als volle breedte. Onder 80 mm breed past ze niet om de kogel.
2. **Polsring A 6 tot 8 mm naar de elleboog.** Zo is de ruimte tussen de ringen die van het handdetail.
3. **De pinkstomp zit bij de pols, niet op 80 mm.** De bol op de sheet ligt in beide aanzichten naast de pols. `pinky_01_r` draagt daardoor niets en `tools/bot_check.py` meldt één FOUT. Wil de lead een stomp aan het pinkbot, dan komt er in beide aanzichten een vierde vinger bij die de sheet niet heeft.
4. **Slang C loopt tot band 3** in plaats van tot band 2, zoals op de sheet.
5. **Hoepel A steekt de schouder niet meer over.** Op de sheet begint hij boven op de kast.
6. **Envelopes.** De onderarm komt tot 56,8 mm van de as (nu toegestaan: 54). `parts.json` v6 moet dat ruimer zetten.

## Marges in de standen

`pose_check.py`: 0 botsingen in alle standen binnen de grens en 0 in de rasters van pols en schouder. De drie standen van de beelden zijn ook schoon.

| Waar | Krapste marge |
|---|---|
| Kast tegen de kogel | 2,3 mm (middenbalk) |
| Kast tegen de romp, 60 zwaaien met 60 draaien | 1,2 mm (bovenste zijbalk voor tegen het grote tandwiel) |
| Kast tegen de romp, de gewone standen | 25 mm |
| Band 1 tegen band 2 bij 125 graden elleboog | 4,1 mm; bij 130 raken ze |
| Polsring A tegen ring B bij 55 graden kantelen | 3,8 mm |
| Polsring A tegen de duim bij 55 graden kantelen | 2,2 mm |
| `pols_ruimte.py`, DOEL=55 | PASS, 57,2 graden; krapst tussen kabel F en de pinkknokkel |
| Buigkantregel | 1,0 mm over bij band 1, 3,3 bij band 2 |

De marges gelden voor kale vormen. Klinknagels en boutkoppen gaan ervan af.

## Stand

Graden om Z, Y en X van de segmentruimte, in die volgorde na elkaar. Staat als `STAND_ARM`, `STAND_HAND` en `AANPASSING` in `tools/blockout_beelden.py`.

- **Armbeelden:** bovenarm (11, -19, -23), elleboog -25, hand (4, 7, 13). Wijsvinger -2, -10, -8; middelvinger -15, -15, -10; ringvinger -15, -8, -5; duim -3, 2, 2.
- **Handbeeld:** hand (-2, -36, 0). Wijsvinger -10, 58, 13; middelvinger 3, 31, 16; ringvinger 3, 17, 14; duim -8, -6, -4.
- **Schouderbeeld:** alleen de elleboog, 20 graden.
- **Camera's:** de armbeelden kijken recht van opzij (`lateraal`) en recht van voren (`voor`) naar het lichaam, met `omhoog` boven. Beeldhoogte 0,878 (zij), 0,942 (voor), 0,290 (schouder, rol -44) en 0,151 (hand, rol 28).

## Wat nog afwijkt, per aanzicht

- **Zij.** De omtrek loopt van kast tot vingertop mee. De kast is bovenaan 10 tot 15 mm te breed aan de voorkant. Band 1 en band 2 staan te ver uit elkaar, met de vork en naafschijf ertussen waar de sheet stangen heeft. Boven de pols is de arm te dun.
- **Voor.** Loopt mee. De kast steekt bovenaan ongeveer 30 mm verder naar buiten, onderaan 10: dit is de grootste fout in de omtrek. De schouderband die op de sheet naar de borst loopt, hoort bij de romp en ontbreekt. De naafschijf steekt uit waar de sheet smal is.
- **Schouder.** Zelfde bouw: kast van balken, raam onderaan, lamp op de plaat, buizen die eruit steken. De onze is forser en opener, en binnenin zit nog geen mechaniek.
- **Hand.** Zelfde bouw: twee ringen, vingers die uit de ring komen, geen palm. De duim en de pinkstomp staan niet op dit detail van de sheet. De pols moet 36 graden opzij om de vingers zo te spreiden.

Voor de bouw van v6: de dunne plek boven de pols (X 480 tot 512) vraagt om koperen leidingen en busjes buiten de drie buizen, zoals op de sheet. Hoeveel ruimte daar is, moet `pols_ruimte.py` dan uitwijzen.

## Niet nagegaan

- Of slang C bij 125 graden buiging echt lang genoeg is. Geschat is 240 tot 265 mm nodig en ze is 290. Ze is niet gesimuleerd, en `pose_check.py` slaat kabels over twee botten over.
- Of slang C de romp raakt bij een hangende arm. Ze hangt aan de binnenkant, zoals op de sheet, en `pose_check.py` kijkt niet naar de romp.
- Of de schouder van het echte personage de kast ruimte laat: de romp in beeld is die van Manny.
- Hoe diep de kast op de sheet echt is: dat volgt uit twee aanzichten en is geen directe meting.
