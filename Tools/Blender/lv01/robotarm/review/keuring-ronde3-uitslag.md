# Robotarm LV 01, blinde keuring ronde 3: uitslag

24 dec 2026, op de v5-bouw (commit `a5c9700`): bovenarm met dikkere bundel, deuk en tweedelige klem, onderarm met slangklem en spalk, hand met rugplaat en gesloten toppen, afwerking per metaalsoort. Bladen lokaal in `blind/ronde3/` (niet in de repo), dit keer A = de sheet. Twee nieuwe juryleden, los van elkaar.

| | Jurylid 1 | Jurylid 2 | Ronde 2 | Ronde 1 |
|---|---|---|---|---|
| Eerste indruk | een stap verschil | een stap verschil | een stap verschil (beide) | een stap verschil (beide) |
| Algemeen, onze / sheet | 6 / 8 | 6 / 8 | 6,5 / 7,5 en 6 / 8 | 5 / 8 (beide) |
| Vakman | de sheet, 85 procent | de sheet, 80 procent | de sheet, 65 en 70 procent | de sheet, 85 en 93 procent |
| Detail | 7 / 8 | 7 / 8 | 7 / 6 en 7 / 8 | 6 / 8 |
| Materialen | 6 / 8 | 6 / 9 | 6 / 8 | 5 en 6 / 8 |
| Bouw | 7 / 6 | 7 / 6 | 7 / 5 en 7 / 6 | 6 / 6 en 7 |
| Karakter | 6 / 8 | 6 / 9 | 6 / 7 | 5 en 4 / 7 en 8 |
| Silhouet | 6 / 9 | 6 / 9 | 6 / 8 | 4 / 8 en 9 |

**Niet geslaagd, en niet vooruit.** De onze blijft op 6, de sheet op 8, en de juryleden zijn zekerder dan in ronde 2. Karakter en silhouet liggen bij jurylid 2 drie punten onder de sheet (de regel laat er twee toe). De scores staan nu twee rondes stil. Volgens `SCORE.md` verandert dan de aanpak, niet de lat.

Wat beide juryleden zeggen, voor de derde ronde op rij in dezelfde volgorde:

1. **Een gedraaide kolom.** Flens, krans van stangen, flens, alles op één as, met klemringen als dikke trommels van bijna gelijke diameter. De sheet is taps, knikt licht bij de elleboog en heeft kabels die 10 tot 20 cm van de arm afhangen.
2. **Kooi en lampje te licht.** Dunne platte strips rond een gladde bol; het lampje een platte schijf zonder gloed. De sheet heeft een zware kap over de schouder met een verzonken lamp die anderhalf tot twee keer zo groot is.
3. **De hand is een klomp.** Een doos van strips met gekrulde vingers. De sheet heeft lange dunne vingers die open hangen, met knokkels breder dan de kootjes.
4. **Te schoon metaal.** Blank chroom op polskogel en bovenarmbuizen, helgele messing, egaal oranje koper. De variatie in metalen vinden beide juryleden goed; ze moet vuiler.

Wat de onze beter doet: bouw (7 tegen 6 bij beiden: elleboogvork, tandwiel, polskogel zijn leesbaar), en ze is op elk blad hetzelfde ding.

## Waarom drie rondes hetzelfde punt bovenaan staat

Ronde 2 vroeg om een handrug als plaat; ronde 3 noemt die plaat een doos en vraagt een open palm van stangen. Ronde 2 vroeg ringen in drie soorten; ronde 3 noemt ze nog altijd trommels. De herstellingen volgden telkens de woorden van de juryleden en voegden onderdelen toe aan dezelfde opbouw. De opbouw zelf is nooit tegen de sheet gelegd: acht ringen tussen schouder en hand waar de sheet er vier smalle heeft, een onderarm die even dik blijft, een hand die in een andere stand staat dan in de sheet.

## De aanpak verandert: silhouet eerst

1. De omtrek van de arm in de sheet wordt gemeten: breedte per station langs de arm, van schouder tot vingertop, in beide aanzichten, naast dezelfde meting op onze maskers (`previews/keur/ronde3/masker_*.png`). Die tabel komt in het logboek en wordt de bron voor `parts.json` v6.
2. Eerst een grijs model zonder detail dat alleen de omtrek haalt, naast de sheet gelegd. Pas als dat klopt, komt het detail terug.
3. De keuringsbeelden krijgen de stand van de sheet (hand open, elleboog licht gebogen) en een warm hoofdlicht met donkere holtes. Beide juryleden noemen het licht als een deel van het verschil.
4. Wat blijft: de gewrichten en hun bewegingsruimte, de bundel van de bovenarm, de variatie in metalen.
