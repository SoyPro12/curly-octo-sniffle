# Opdracht v6: 20_bovenarm

Bestand: `parts/20_bovenarm.py`. Bot: `upperarm_r`. Beelden: `views/sheet_schouder.png` (het belangrijkste), en de bovenste helft van `views/sheet_arm_zij.png` en `views/sheet_arm_voor.png`. Grijs model: de functie `bovenarm()` in `parts/90_blockout.py`, beelden `previews/blockout_v6/schouder_naast.jpg` en `arm_zij_naast.jpg`.

Wat de sheet toont en wij drie rondes misten: de schouder is een **hoekige kast van zware, geklonken balken** met mechaniek ertussen en een grote lamp op een plaat; eronder loopt een **bundel van drie ongelijke buizen** vrij naar de elleboog, één keer bijeengehouden door een strip. Wij hadden een bol met dunne stroken, een ronde kraag en twee ronde klemmen.

Vervalt (haal uit je bestand): `kraag`, `kooi`, `kooimechaniek`, `klem_0`, `klem_1`, de twee `dunne_stangen`, de oude `lampplaat` en `lamp`.

Nieuw (maten in `parts.json`, items van `20_bovenarm`, en in `MATEN`):
- **kast**: staanders, dwarsbalken en bovenbalk van 14 breed en 4 dik, zoals het grijze model ze plaatst. Maak er geklonken schroot van: de ene balk over de andere, een bout met ring op elke kruising, ongelijke randen, één staander van hoekijzer met gaten, één kruising met ijzerdraad. De kast is het zwaarste wat de arm heeft; ze mag niet als draadwerk lezen.
- **basisraam**: het rechthoekige raam onderaan de kast (X 0.088 tot 0.104) waar de drie buizen doorheen steken, met zadels tegen de buizen en een bout op elke hoek.
- **binnenplaat**: de schijf op de bodem van de kogelpan die de buizen draagt, met twee stroken naar het basisraam.
- **lampplaat** en **lamp**: de plaat helt (de kogel moet eronder). Lens r 0.010 in een rand r 0.015, bol vuil glas. `ob["keep_material"] = True` op de lens, materiaal `lamp_oranje` zoals in v5.
- **kastmechaniek**: twee tandwielen en twee hefbomen binnen de kast, zichtbaar door de openingen aan voor- en achterkant.
- **dunne_stang** en **koperen_stang**: de koperen stang is nieuw en maakt de bundel aan de voorkant 8 tot 10 mm breder (het grijze model was daar te smal).
- **band_1**: een strip die de omtrek van de bundel volgt op 3 mm, met twee boutoren (achter en buiten). Geen cirkel.
- **bus_A** boven op de kast en **bus_A_eind** op band 1; **bus_B_eind** verhuist naar het basisraam.

Ongewijzigd, laat staan: `kogelpan`, `buis_A`, `buis_B`, `buis_C` (ze beginnen nu in de binnenplaat op X 0.055), het brugblok, `vork`, `pen`, `naafschijf`, `penmoer`, en de bus van hoepel B (nu op band 1) en van slang C op het brugblok.

Grenzen die je moet houden:
- De kogel (r 0.034 om de oorsprong) hoort bij `10_schouderbasis`. De kast had op het grijze model 2.3 mm tot de kogel en 1.2 mm tot het grote tandwiel van de romp in de uiterste stand. Zet aan de binnenkant van de balken (naar de kogel) en aan de kant van de romp (Z plus, boven X 0.030) geen koppen of ringen, en houd het kastmechaniek buiten r 0.040 van de oorsprong.
- Buigkantregel bij band 1: de voorkant (Y min) op X 0.202 tot 0.222 mag niet verder dan het grijze model (Y -0.0279), de koperen stang niet voorbij Y -0.031. Geen oor, bout of klinknagel aan de voorkant.

Toets: `python3 tools/bl.py --log logs/v6_bovenarm_pose.log --extra tools/bot_check.py,tools/pose_check.py -- --parts 10,20 --views none` (zonder `POSES` draait ook het schouderraster: 30 en 60 graden zwaaien met draai -60, 0 en 60), en met `--parts 10,20,30` voor de elleboog zodra de onderarm van je buur bouwt. Alles moet schoon blijven.

Kijk daarna naar `previews/v6_bovenarm/schouder_naast.jpg`: leest het als dezelfde kast als links, even zwaar en even rommelig? Is de lamp van op twee meter te zien? Zo niet, herstel eerst de grote vorm.

Meld ook: de kleinste afstand kast tot kogel en kast tot romp over het schouderraster, de breedte van de bundel op X 0.150 in zij en voor, en de voorste Y van band 1.
