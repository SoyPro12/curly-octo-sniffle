# Opdracht v4: 30_onderarm

Bestand: `parts/30_onderarm.py`. Bot: `lowerarm_r`. Beelden: `views/sheet_arm_voor.png` en `views/sheet_arm_zij.png` (de onderarm als bundel), `views/sheet_hand.png` (de polsringen).

Wat de jury zag: een gladde koker die even breed is als de kragen, met dunne stangen er strak tegenaan. Wat de sheet toont: één dunne buis met een handvol stangen eromheen waar je tussendoor kijkt, drie banden van gebogen plaat, en een arm die naar de pols smaller wordt. Het omwikkelde draad en de messing koppelingen vond de jury het beste van de arm: hou ze en maak er meer van.

Nieuw of gewijzigd (alle maten in `parts.json`):
- **hoofdbuis** (de draagbuis): r 0.0095 in plaats van 0.014. De huls vervalt; er komt een mof r 0.0115 van X 0.384 tot 0.400 met gewikkeld ijzerdraad.
- **zijstangen**: r 0.0055, en ze lopen naar de pols toe: as op r 0.0235 bij X 0.333 en op r 0.0190 bij X 0.490, op hoek 45 en 135. Messing hulzen r 0.008 op de plaatsen uit het item. In klem 2 elk een klemblokje.
- **dunne stangen**: drie (hoek 270, 215 en 325), de laatste twee lopen ook toe. De reparatie met ijzerdraad op 270 blijft.
- **klem 3** (nieuw): band r 0.0265 tot 0.0305, X 0.415 tot 0.427, 5 graden scheef, oor op hoek 90 tot Y 0.040, drie klinknagels, drie bruggetjes naar de dunne stangen.
- **bus F** op het ondervlak van klem 2 en **bus F_eind** op het bovenvlak van polsklem A, op de punten uit de items.

Ongewijzigd, laat staan: tong, tonghals (alleen de overgang naar de dunnere buis), klem 2 (maat, plaats, lip, klinknagels, bus C_eind, busjes D), polsklem A (maat, uitsparingen, busjes D_eind), polsstangen, polsas, polsklem B, polskegel, polskom. De pols is in v3 nagemeten tot 55 graden kantelen: verander tussen X 0.496 en 0.5465 niets aan de buitenvorm.

Karakter: klem 2 en de polsklemmen mogen een deuk, een las of een vervangen bout krijgen zolang hun buitenmaat en hun voorkant (hoek 240 tot 300 bij klem 2) gelijk blijven. De arm moet van op twee meter smaller worden naar de pols.

Blijf vrij: de buigkantregel (`beweging.elleboog`), de regel van de pols (`beweging.pols`, item `polskegel`).

Meld ook: de kleinste lucht tussen de draagbuis en elke stang op X 0.34, 0.42 en 0.47, de buitenste straal van de bundel op die drie plaatsen, en de uitvoer van `DOEL=55 python3 tools/bl.py --log logs/v4_pols.log --extra tools/pols_ruimte.py -- --parts 30,40 --views none` (de hand wordt tegelijk herbouwd; lukt de run niet, meld dat).
