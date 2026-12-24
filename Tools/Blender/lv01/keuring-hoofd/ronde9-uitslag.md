# Hoofd LV 01, ronde 9: uitslag

24 dec 2026. Regel: [`../keuring-hoofd.md`](../keuring-hoofd.md). Het MetaHuman-hoofd van het Tripo-hoofd v1, afgewerkt door Opus (`hoofd_mh.py`: rechteroor hersteld, hals en plooien dichter op v1, rimpels als normal map). Twee nieuwe juryleden, bladen grijs, A = model, B = portret (geloot, seed 56718). Nieuw: een derde blad, driekwart, zonder portret: C = het Tripo-hoofd v1, D = het MetaHuman-hoofd met normal map.

| | Jurylid 1 | Jurylid 2 |
|---|---|---|
| Eerste indruk | dezelfde man | dezelfde man |
| Gelijkenis | 7 | 7,5 |
| Schedel en voorhoofd | 9 | 9 |
| Wenkbrauwboog | 7 | 8 |
| Ogen en oogkassen | 4 | 6 |
| Neus | 6 | 7 |
| Mond en lippen | 5 | 6 |
| Kaak en kin | 7 | 8 |
| Oren | 6 | 6 |
| Hals | 5 | 7 |
| Driekwart: wie lijkt meer | D, een fractie | D, klein verschil |
| Doorlaten als fotorealistisch hoofd | nee | nee |

**Geslaagd volgens de regel**: beide juryleden zeggen "dezelfde man", en kaak en kin en de wenkbrauwboog halen bij beiden 6 of meer. Het cijfer ligt een halve tot een hele punt onder ronde 6 (v1: 8 en 8). Op de nieuwe slotvraag antwoorden beiden nee, met de ogen als eerste reden.

## Wat beide juryleden zeggen

- De omtrek klopt in beide aanzichten binnen 1,5 tot 2 mm, en ooglijn, neusbasis, mondlijn en kin liggen op de juiste hoogte.
- De ogen breken de gelijkenis. De irissen staan samen 5 mm te dicht bij elkaar (215 tegen 231 px), de plooi onder de wenkbrauw hangt 3 mm te hoog zodat het model staart waar het portret loert, en van opzij is het oog een donkere spleet zonder oogbol of lidrand.
- De onderlip is een vlakke band met een tweede rol eronder, die als dubbele lip leest.
- De neusgaten zijn ondiepe deukjes; de neuspunt is van voren te bol.
- De oorklep is een staaf van 23 tot 27 mm die doorloopt in de lel; een gehoorgang ontbreekt.
- Op wangen en hals lopen evenwijdige verticale strepen die als boetseerstreken lezen.
- De schouderlijn begint 13 tot 23 mm te hoog (onzeker, het portret draagt kleren).

## Wat het driekwartblad zegt

- C en D hebben dezelfde omtrek (gemiddeld verschil minder dan 2 grijswaarden op 255). De weg door MetaHuman en terug heeft de vorm dus niet gekost.
- D is beter in de ogen (pupil, oogwit, geen gat boven het verre oog) en in de fronsgroeven; C is beter in de huid van de hals.
- In beide: wallen als drie gestapelde rollen, geen leesbare kaakhoek van schuin voor, een snede bij het sleutelbeen.
- Jukbeen en oogkas zijn in de diepte geloofwaardig.

## Wat ik hiermee doe

De ogen in deze beelden zijn niet de ogen van het eindmodel: de oogbollen zijn gladde bollen van MetaHuman met een ingekleurde iris, en de leden staan in de stand waarin de tracker ze openzette. De stand van de irissen, de bolling van het hoornvlies en de dikte van de lidrand komen met de echte MetaHuman-ogen en de gezichtsrig. De hangende plooi hoort in de rustuitdrukking van de rig (leden een derde dicht, wenkbrauwen omlaag) en niet in een nieuwe ronde boetseren op de mesh: ronde 8 liet zien dat boetseren met code op oogleden en lippen nieuwe fouten maakt.

De volgende stap is daarom de terugweg naar MetaHuman op de desktop: het afgewerkte hoofd als sjabloon, de rig bouwen, een rustuitdrukking zetten en dan opnieuw keuren, met echte ogen. De onderlip, de neusgaten en de oorklep gaan mee als opdracht voor die ronde, voor zover de rig of de schuifregelaars van MetaHuman ze kunnen dragen.

De rapporten: [`ronde9-jury1.md`](ronde9-jury1.md), [`ronde9-jury2.md`](ronde9-jury2.md).
