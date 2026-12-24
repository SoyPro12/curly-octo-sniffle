# Opdracht v6: 30_onderarm

Bestand: `parts/30_onderarm.py`. Bot: `lowerarm_r`. Beelden: de onderste helft van `views/sheet_arm_zij.png` en `views/sheet_arm_voor.png`, en de pols in `views/sheet_hand.png`. Grijs model: de functie `onderarm()` in `parts/90_blockout.py`, beelden `previews/blockout_v6/arm_zij_naast.jpg`, `arm_voor_naast.jpg` en `hand_naast.jpg`.

Wat de sheet toont en wij misten: de onderarm is **geen as met trommels**. Het zijn drie ongelijke buizen die van de elleboog naar de pols toelopen, twee keer bijeengehouden door een strip die de bundel volgt (de grootste vlak onder de elleboog), met koperen leidingen erlangs, en onderaan één brede geklonken polsring. Wij hadden een hoofdbuis met ronde klemmen, een kegel en twee polsklemmen.

Vervalt (haal uit je bestand): `hoofdbuis`, `zijstangen`, `dunne_stangen`, `klem_2`, `klem_3` als ring om de arm, `polsklem_A`, `polsstangen`, `polsas`, `polsklem_B`, `polskegel`, de oude `polskom`.

Nieuw (maten in `parts.json`, items van `30_onderarm`, en in `MATEN`):
- **buis_1, buis_2, buis_3**: r 0.0095, 0.008 en 0.006, elk van een ander metaal; buis 2 en 3 lopen na band 3 als stang door, met een verloopstuk. Buis 1 komt uit de tonghals.
- **kromme_stang**: aan de voorkant, r 0.003.
- **band_2** (X 0.333 tot 0.365): de grootste band van de arm, een gehamerde strip om de bundel met twee boutoren en vier steunblokjes naar de buizen. Hier komen buis 2 en 3 vandaan: laat zien hoe ze vastzitten (een voet, een las, een beugel).
- **band_3** (X 0.452 tot 0.478): kleinere strip met één boutoor.
- **herstelklem**: de slangklem van v5 (slot, wormschroef, staart), nu klein om buis 1 en 2 samen op X 0.412 tot 0.421.
- **leidingen_boven_de_pols**: twee koperen leidingen met busjes tussen band 3 en polsring A. Het grijze model was daar 16 tot 19 mm te smal; de sheet is er 48 tot 54 breed.
- **polsring_A** (X 0.512 tot 0.532, r 0.018 tot 0.022): breed en dik, geklonken, met een dwarsplaat waar buis 1 en de twee stangen in vastzitten. Kijk naar het handdetail van de sheet: twee zulke ringen vormen de pols.
- **polskom**: smal (r 0.0155) en donker, tussen de ringen.
- De kabelbussen volgens `interfaces.kabelbussen`: C_eind op band 3, F op band 2 en F_eind op polsring A, D op band 2 en polsring A, E op polsring A.

Ongewijzigd, laat staan: `tong`, `tonghals` en alles van de elleboog aan deze kant.

Grenzen die je moet houden:
- Elleboog: bij 125 graden was er op het grijze model 4.1 mm tussen band 1 en band 2. Niets van band 2 mag verder naar de elleboog of verder naar voren dan het grijze model (Y -0.0255); oren, bouten en steunen alleen achter en buiten. Buigkantregel: voorkant hoogstens 0.52 keer de afstand tot de elleboog.
- Pols: `DOEL=55 python3 tools/bl.py --log logs/v6_pols_onderarm.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` moet PASS geven (de hand wordt tegelijk herbouwd; lukt de run niet, probeer het later één keer opnieuw). Op het grijze model: 57.2 graden, 3.8 mm tussen ring A en ring B, 2.2 mm tussen ring A en de duim. Klinknagels van ring A op het midden van de ring, niet op de rand naar de hand; de leidingen eindigen in de dwarsplaat en steken niet voorbij X 0.532.

Toets: `POSES=bouw,elleboog_90,elleboog_125 python3 tools/bl.py --log logs/v6_onderarm_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 20,30 --views none` (de bovenarm wordt tegelijk herbouwd) en het polsraster van `tools/pose_check.py` met `--parts 30,40`.

Kijk daarna naar `previews/v6_onderarm/arm_zij_naast.jpg` en `arm_voor_naast.jpg`: loopt de onderarm toe zoals links, en zie je losse buizen met lucht ertussen of weer een kolom?

Meld ook: de breedte op de stations band 2, onderarm midden, band 3, onderarm onder en polsring A (zij en voor) naast de sheet, de hoek tot waar de pols schoon blijft, en de marge bij de elleboog op 125 graden.
