# Opdracht v6b: 20_bovenarm

Bestand: `parts/20_bovenarm.py`. Beelden: `views/sheet_schouder.png`, de bovenste helft van `views/sheet_arm_zij.png` en `views/sheet_arm_voor.png`; de onze in `previews/keur/ronde4/`.

Wat beide juryleden zagen: "De schouder is een doos, geen kooi": "een rechthoekig blok van vlakke, geperforeerde platen", "het lampje midden in een dichte plaat, je kijkt er nauwelijks doorheen", "van voren zie je het lampje helemaal niet". En: "de bovenarm is twee of drie dunne buizen en leest niet als bundel", "de klemmen zijn kleine rechthoekige plaatjes die op afstand wegvallen".

Vier ingrepen (maten in `parts.json`, noten met "v6b"):
1. **Lampplaat wordt een klein paneel in een zwaar raam.** Paneel X 0.040 tot 0.084, Y -0.026 tot 0.018, 5 dik, in een raam van vier strips (14 breed, 5 dik) die op de hoeken over elkaar liggen en voorbij de hoek doorlopen, met een bolle bout met ring op elk eind. Alles daarbuiten wordt open vak: tussen het raam, het basisraam, de staanders en de bovenbalk kijk je op de kogel, de pan en het kastmechaniek. **Haal elke rij kleine gaten weg** (het hoekijzer met sleufgaten, de geperforeerde randen): vervang het hoekijzer door een volle, zware strip of maak het dicht. De balken van de kast mogen 1 mm dikker lijken door een afgeschuinde, stompe rand; de omtrek van de kast blijft die van v6.
2. **De lamp kantelt 25 graden naar voren** op een gelaste wig, in een korte pot (r 0.015, 8 diep), zodat de lens ook van voren te zien is. Lens r 0.010, bol vuil glas, `keep_material` en `gloei()` zoals nu. Zet op het lensobject `ob["lens_midden"]` (middelpunt van het glas in de bouwruimte, drie getallen) en `ob["lens_as"]` (de as naar buiten, genormeerd). Controleer in `arm_voor` dat je de lens ziet en in `arm_zij` dat ze nog rond leest.
3. **Buis C blijft dik** (r 0.0095 tot X 0.236). De drie buizen moeten als drie dikke, rustige buizen lezen: haal van de buizen zelf wat ze breekt (hulzen, moffen, wikkels) tot hoogstens één per buis.
4. **Band 1 staat van de bundel**: 6 dik en 5 van de bundel, zodat hij rondom 9 tot 11 mm buiten de bundel staat, behalve aan de voorkant (Y min), die exact blijft zoals in v6 (buigkantregel, voorste Y -0.0277). Een breed, rustig, donker vlak met drie grote bouten (kop r 0.0045) en de spanbouten in de oren. De bussen op de band verhuizen mee naar het nieuwe buitenvlak (meld de nieuwe punten).

Blijft: kogelpan, binnenplaat, basisraam, de staanders en balken van de kast (behalve de gaten), kastmechaniek, vork, pen, naafschijf, de koperen en de dunne stang, de bussen.

Grenzen: kast tot kogel was 4.2 mm en kast tot romp 2.9 mm over het schouderraster; niets van je ingrepen mag daar dichterbij komen. De gekantelde lamp steekt naar buiten en naar voren: houd haar binnen X 0.040 tot 0.084.

Toets: `python3 tools/bl.py --log logs/v6b_bovenarm/pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 10,20,30 --views none` (alle standen en het schouderraster schoon, elleboog tot 125 graden).

Meld ook: de afstand band 1 tot band 2 bij 125 graden als je die kunt meten, hoeveel procent van het buitenvlak van de kast nu open is, en of de lens in `arm_voor` te zien is (hoeveel pixels breed op 640 hoog).
