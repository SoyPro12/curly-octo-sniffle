# Robotarm LV 01, blinde keuring ronde 1: uitslag

23 dec 2026. Sleutel: A = karaktersheet, B = onze render (`review/keys/ronde1.txt`, lokaal). De bladen staan niet in de repo, omdat ze Jonas' referentiebeelden bevatten.

| | Jurylid 1 | Jurylid 2 |
|---|---|---|
| Oordeel | een stap verschil | een stap verschil |
| Algemeen, sheet / onze | 8 / 5 | 8 / 5 |
| Kiest als vakman | de sheet, 85 % | de sheet, 93 % |
| Detail | 8 / 6 | 8 / 6 |
| Materialen | 8 / 5 | 8 / 6 |
| Bouw | 6 / 6 | 7 / 6 |
| Karakter | 7 / 5 | 8 / 4 |
| Silhouet | 8 / 4 | 9 / 4 |

**Niet geslaagd.** De regel vraagt "dezelfde klasse" bij beiden, algemeen hoogstens 1,5 punt onder de sheet en geen criterium meer dan 2 punten eronder. We zitten 3 punten onder de sheet, en silhouet (4 en 5 punten), karakter (tot 4) en materialen (tot 3) vallen buiten de marge. Bouw is gelijk of 1 punt lager: de gewrichten en de botsingsvrije standen zijn het sterke deel.

Beide juryleden noemen los van elkaar dezelfde drie punten, in dezelfde volgorde:

1. **Eén koker in plaats van een bundel.** Boven- en onderarm zijn elk een dichte cilinder, bijna zo breed als de kragen, van schouder tot pols even breed. De sheet toont losse buizen en stangen van ongelijke dikte met lucht ertussen, bijeengehouden door scheve klemringen, en een arm die naar de pols versmalt.
2. **De hand leest niet als hand.** Vierkante, dikke kootjes zonder knokkels, in een gesloten krul. De sheet toont dunne kootjes met bolle scharnierknokkels die uitwaaieren vanuit de pols.
3. **De schouderkooi is klein en dicht, het lampje groot en schoon.** De sheet toont een open kooi over de schouder met mechaniek erin en een klein, vuil lampje.

Daarbij: één egale laag roest zonder donkere naden, blank gesleten randen of deuken, en drie van onze vier beelden te donker.

Wat blijft: de gewrichten en hun bereik (elleboog 125°, pols 55°, vingers), de botindeling, de wikkeldraad en messing koppelingen op de onderarm, de controles.

Gevolg: `parts.json` v4 met een nieuwe opbouw van boven- en onderarm (bundel), hand (kootjes en knokkels) en schouderkooi, daarna een tweede bouwronde en een keuring met twee nieuwe juryleden.
