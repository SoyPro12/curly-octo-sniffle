# v6: het silhouet van de sheet, gemeten

Geschreven door de lead op 24 dec 2026, na ronde 3 van de blinde keuring (6 tegen 8, twee rondes zonder vooruitgang). Dit bestand is de bron voor `parts.json` v6. Eerst komt er een grijs model dat alleen de omtrek haalt; pas daarna detail.

## Waarom

Drie rondes lang stond hetzelfde punt bovenaan: "een gedraaide kolom van trommels op één as". Drie rondes lang kwamen er onderdelen bij op dezelfde opbouw. De opbouw zelf is nooit naast de sheet gemeten. Dat is nu gedaan, op `views/sheet_arm_zij.png`, `sheet_arm_voor.png`, `sheet_schouder.png` en `sheet_hand.png`.

## Schaal

- Hele arm (zij en voor): elleboog tot pols is in de sheet ongeveer 440 px en bij Manny 272 mm, dus ongeveer 0,62 mm per pixel.
- Schouderdetail: een hoofdbuis is 60 px dik en bij ons 22 mm, dus ongeveer 0,37 mm per pixel.
- Handdetail: de buis van de onderarm is 100 px dik, de ringen 190 px. Maten hieronder in buisdiameters.

Leesfout: ongeveer 5 px, dus 3 mm op de hele arm. De sheet is geschilderd en is niet op elk beeld hetzelfde ding. Waar de beelden elkaar tegenspreken, staat hieronder welke we volgen.

## Wat de sheet heeft, van schouder naar vingertop

| Station | Sheet | v5 | v6 |
|---|---|---|---|
| Schouderkast | Een kast van dikke, geklonken balken (12 tot 15 mm breed, 4 tot 5 dik) over de buitenkant van de schouder: 125 tot 130 mm hoog, 85 mm van voor naar achter, 70 mm van buiten naar binnen. Ze begint boven het gewricht en eindigt een derde van de bovenarm lager in een rechthoekig raam waar de buizen doorheen steken. Mechaniek zichtbaar tussen de balken. | Kooi van dunne stroken op een bol om het gewricht (r 62 tot 69), een ronde kraagschijf van 86 mm, daaronder klem 0. | Kast van balken, onderaan een rechthoekig basisraam om de bundel op X 88 tot 104. De kraag krimpt tot een binnenplaat die je niet in het silhouet ziet. Klem 0 vervalt: het basisraam doet haar werk. |
| Lamp | Lens ongeveer 20 mm, in een dikke geboute rand van 30 mm, op een plaat op de buitenkant, laag op de kast. Bol glas, hete kern, gloed op het metaal. | Lens 12 mm, vlak. | Lens r 10, rand r 15, 3 mm verzonken, bol glas. |
| Bundel bovenarm | Twee dikke buizen (elk ongeveer 22 mm) en dunne stangen, samen 50 tot 55 mm breed, 105 mm lang zonder onderbreking. | Drie buizen (22, 21, 19), onderbroken door kraag en klem 0. | Zelfde buizen, van het basisraam tot klem 1 niets eromheen. |
| Band 1, boven de elleboog | Een strip die om de buizen gebogen is (geen cirkel om de as), 19 mm breed, met boutoren; grootste maat 74 mm. | Klem 1: ronde ring, 72 mm, 26 breed. | Strip die de omtrek van de bundel volgt op 3 mm, 20 breed, 4 dik, twee boutoren. |
| Elleboog | Een naaf van ongeveer 46 mm met ringen, en schakels met boutgaten. | Vork, naafschijf 52 mm, tong. | Ongewijzigd. Beide juryleden vinden dit het sterkste stuk. |
| Band 2, onder de elleboog | De grootste band: 84 mm, 40 breed. | Klem 2: ronde ring, 72 mm, 30 breed. | Strip om de bundel, 35 breed, zo groot als de buigkantregel toelaat, de oren achter en buiten. |
| Bundel onderarm | Twee of drie dikke buizen die naar de pols toelopen: 62 mm breed boven, 50 mm onder. | Eén buis van 19 mm, twee zijstangen van 11 mm, drie dunne stangen: een krans. | Drie ongelijke buizen (19, 16 en 12 mm) en één dunne kromme stang. |
| Band 3 | Op 65 tot 76 procent van de onderarm, 60 mm, 28 breed. | Klem 3: slangklem op 53 procent, 9 breed. Daarna polsklem A (66 mm), polsklem B (54 mm), kegel en kom. | Band 3 op X 452 tot 478. De slangklem wordt een kleine herstelling om twee buizen, geen ring om de arm. Polsklem A en B, kegel en kom vervallen. |
| Pols | Handdetail: twee brede geklonken ringen van 1,9 buisdiameter (ongeveer 40 mm), elk ongeveer een buisdiameter breed, met korte stangen en busjes ertussen. | Polsklem A en B, kegel, kom, blanke kogel, ovale handring. | Polsring A op de onderarm (X 520 tot 538, r 22) en polsring B op de hand (12 tot 30 mm voorbij het gewricht, r 22). De kogel zit ertussen, donker en vet. |
| Hand | De vingers komen recht uit de ring: geen handpalm. Elke vinger is een stang met ronde knokkelschijven. Schacht 0,38 buisdiameter (8 mm), knokkel 0,6 (13 mm). Ze hangen open, licht gekromd. | Handblok, rugplaat met vensters, twee dwarsbanden, duimkap. Schacht 8,8 mm, knokkel 13 mm. | Geen plaat, geen banden, geen blok. Elke middenhandstang wordt een eerste vingerlid met een knokkelschijf tegen ring B. De kootjes zelf blijven. |
| Kabels | Een koperen hoepel van ongeveer 115 mm doorsnee om de schouder, een tweede kleinere, en een zwarte lus die van de elleboog 60 mm van de arm af hangt, 200 mm lang. | Leidingen dicht tegen de arm. | Hoepel A met een straal van 55 mm, los van de kast. De slang C en de kabel F hangen 50 tot 60 mm door. |

## Stand en licht van de keuringsbeelden

De sheet toont de arm hangend met de elleboog ongeveer 25 graden gebogen en de hand open. Onze beelden hadden de hand in een klauw. De sheet heeft een warm hoofdlicht en donkere holtes; de onze waren vlak belicht. Beide worden aangepast in `tools/keur_beelden.py`. Het zwarte gat in de romp achter de schouder gaat dicht.

## Wat blijft

- De gewrichten en hun bewegingsruimte: schouder, elleboog tot 125 graden, pols 55 graden kantelen in elke richting.
- De buigkantregel: aan de voorkant (-Y) steekt niets verder uit dan 0,52 keer de afstand tot de elleboog.
- Elk object star aan één bot; alleen kabels aan twee.
- De variatie in metalen. Beide juryleden van ronde 3 vinden die beter dan de sheet; ze moet vuiler.

## Wat we niet volgen

- Het handdetail toont drie vingers zonder duim, de hele arm toont er vier met een duim. Wij houden duim, drie vingers en de afgebroken pink.
- De sheet toont niet hoe schouder en pols draaien. Onze kogels blijven, uit het zicht.
