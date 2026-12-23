# Robotarm LV 01: hoe een keuring verloopt

Geschreven door de lead op 23 dec 2026, voor de eerste bouwronde, en niet aangepast om een uitkomst te laten passen. Moet de lat verschuiven, dan beslist Jonas dat, en het logboek zegt wanneer en waarom.

## De lat

Naast het schouderdetail en het handdetail van de karaktersheet gelegd, plaatst een kijker onze render in dezelfde klasse: hetzelfde ding, even echt, even oud.

Het gevoel beslist. Getallen sturen het herstel; ze beslissen niet.

## Het gevoel

Een mechanische arm die iemand in een werkplaats zonder geld heeft gebouwd uit wat er lag: buizen, stangen, klemringen, tandwielen, een open kooi over de schouder met een zwak oranje lampje. Alles is roestig, gedeukt en vaak hersteld. Ze oogt zwaar en fragiel tegelijk: ze werkt nog, maar je verwacht dat er elk moment iets blokkeert.

## Controle A: is het juist gebouwd? (tegen onze eigen getallen)

Bron van waarheid: `parts.json`. Uitgevoerd door `tools/assembly_check.py`, `tools/bot_check.py` en `tools/pose_check.py`, en door een verse inspecteur die niets gebouwd heeft, **op de bestanden die echt gerenderd worden** (opnieuw na elke late wijziging).

| # | Toets | Geslaagd als |
|---|---|---|
| A1 | Elk deel binnen zijn envelope | `[part] ... envelope OK` voor alle vijf |
| A2 | Aantallen uit `parts.json` (v4: stroken van de kooi 5, buizen van de bovenarm 3, dunne stangen 2 en 3, zijstangen van de onderarm 2, bouten van kraag en flens 8, kootjes 12, polsstangen 4; in v3 waren het 6 stroken en 2 en 2 zijstangen) | exact |
| A3 | Samenbouw | geen open bevestiging, geen zwevend object, geen overlap tussen delen die niet aan elkaar vastzitten |
| A4 | Botten | `[bot]`: 0 fouten; elk object aan één bot, alleen kabels aan twee |
| A5 | Bewegende delen | `[pose]`: elke stand onder de schone grens is schoon (elleboog tot 125 graden, schouder, pols, hand open, greep en vuist) |
| A6 | Draaipunten | schoudergewricht in (0, 0, 0), elleboogpen door (0.2777, 0, 0) langs Z, polskogel in (0.5502, 0, 0), elk vingerscharnier op de oorsprong van zijn bot, op 0.5 mm |
| A7 | Wat deze arm moet hebben | het oranje lampje op de buitenkant van de kooi; de haak boven op de schouder; de naafschijf op de buitenkant van de elleboog; twee brede polsringen; duim en drie vingers met elk drie kootjes; de pink afgebroken |

## Controle B: de blinde keuring (dit is de uitslag)

Twee verse juryleden. Ze hebben niets gebouwd, geen eerdere ronde gezien, en weten niet welke kant van ons is. Elk krijgt alleen de bladen in `review/blind/<ronde>/` en de alinea "Het gevoel" hierboven. Op elk blad staan twee beelden naast elkaar, A en B, in willekeurige volgorde: een uitsnede van de karaktersheet en onze render uit dezelfde hoek, even groot en met dezelfde JPEG-compressie. Bladen: schouder, hand, de hele arm van opzij, de hele arm van voren.

Elk antwoordt, in deze volgorde:
1. Eerste indruk, voor je goed kijkt: welke oogt als het duurdere werk, en hoeveel scheelt het? (dezelfde klasse / een stap verschil / niet in de buurt)
2. Algemeen, 1 tot 10 voor A en voor B.
3. Welke is van de vakman, en hoe zeker ben je (0 tot 100 procent)?
4. De drie dingen die de zwakkere verraden, het ergste eerst, elk als iets waar een bouwer mee aan de slag kan.
5. De criteria hieronder, 1 tot 10 voor A en B.

| # | Criterium | Wat het echt vraagt |
|---|---|---|
| B1 | Detail | Beloont het een blik van dichtbij, of wordt het kaal als de camera nadert? |
| B2 | Materialen | Gebruikt, zwaar en echt, of schoon en plastic? |
| B3 | Bouw | Geloof je dat dit in elkaar zit en kan bewegen: houdt elk stuk iets vast? |
| B4 | Karakter | Zelfgebouwd, scheef en hersteld, of een net fabrieksontwerp? |
| B5 | Silhouet | Leest de vorm als dezelfde arm: kooi, lampje, buizenbundel, klemmen, knokige hand? |

**Geslaagd:** beide juryleden zeggen "dezelfde klasse" of beter voor de onze, **en** geven de onze algemeen hoogstens 1,5 punt minder dan de sheet, **en** geen criterium ligt meer dan 2 punten onder de sheet. Een jurylid dat de onze als die van de vakman kiest, of minder dan 65 procent zeker is, telt als geslaagd voor dat jurylid.

**Blijven de scores twee rondes steken, dan verandert de aanpak, niet de lat.**

## Wat deze keuring niet kan, en wie het opvangt

- De sheet is een geschilderd AI-beeld met eigen licht; de onze is een render zonder textures uit foto's. De toets helt daardoor naar de sheet. Staat in elk verslag van een uitslag.
- De juryleden zien stilstaande beelden. Of de arm goed beweegt, toont Controle A5 in cijfers en beoordeelt Jonas in animatie (poort 3).
- Juryleden zijn mild, en de toets kan lekken (bestandsnamen). Niets heet "ons", en de juryleden krijgen de opdracht hints te negeren.
- **Geslaagd betekent "klaar om aan Jonas te tonen", niet "goedgekeurd".** Zijn ogen hebben het laatste woord (poort 2).

## De rondes

1. **Deelronde (elke bouwer):** preview naast het beeld in `views/`, hoogstens drie herstelrondes.
2. **Ronde van de lead:** het geheel bouwen, Controle A, bladen maken, twee verse juryleden, herstellen wat de onze verraadt, opnieuw met nieuwe juryleden.

Elke ronde komt in `BUILD-LOG.md`, met de bladen, de antwoorden, de getallen en wat veranderde. Kloktijden uit `date`.
