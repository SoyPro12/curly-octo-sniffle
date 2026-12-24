# Opdracht v5: 50_kabels en 70_afwerking

Bestanden: `parts/50_kabels.py`, `parts/70_afwerking.py`, en als de meting het vraagt `tools/kleur_meting.py` of `tools/sheet_meting.py`. Beeld: alle vier de uitsneden in `views/`, en onze beelden van ronde 2 in `previews/keur/ronde2/`.

De delen 20, 30 en 40 zijn net herbouwd (v5). Begin met een run van het geheel en lees wat breekt.

## Kabels
- **A**: de bus `bus_A_eind` staat nu op [0.106, 0.0, -0.0312], op de nieuwe klem 0. De kabel moet er weer 0.003 in eindigen.
- **D340**: het klemmetje zat op de band van klem 3. Klem 3 is nu een slangklem (band r 0.0283 op X 0.4165 tot 0.4255, 9 graden scheef). Zet het klemmetje op de nieuwe band, of bind de draad er met ijzerdraad tegen.
- Loop elke kabel na tegen de nieuwe vormen (de dikkere buizen, de tweedelige klem, de rugplaat van de hand): niets mag door metaal lopen. B, C, E en F blijven anders zoals ze zijn.

## Afwerking
Wat beide juryleden van ronde 2 zeiden: "één roest over alles", "slijtage zit alleen in de verf, nergens in het metaal", "alle materialen hebben dezelfde bruine sluier". Materialen kregen 6 tegen 8 voor de sheet. Kijk naar de sheet: het metaal is daar donker bronsbruin met duidelijk blanke, gladde plekken waar iets schuift of wordt vastgepakt, zwarte naden, en koper dat anders van kleur is dan staal.

De laag van v4 legt op elk metaal dezelfde drie dingen (vuil in holtes, sleet op randen, vlekken). Maak er verschil in, per soort en per plaats:
1. **Per soort uit elkaar.** Grijs staal, zwaar roestig staal, gewoon roestig staal, messing en koper moeten naast elkaar als vijf metalen lezen. Meet het: het verschil in gemiddelde kleur en in ruwheid tussen de soorten moet groter zijn dan de spreiding binnen één soort. Koper en messing krijgen aanslag in naden en rond bussen (donkergroen tot zwart, spaarzaam), staal niet.
2. **Blank waar het schuift.** Rond elk gewricht (schouderkogel en pan, elleboogpen en vork, pols, elke knokkel) en waar een klem op een buis zit, is een smalle zone blank gesleten en gladder. De plaatsen van de gewrichten staan in `parts.json` (`botten`, `interfaces`) en `kaders.json`.
3. **Zwart vet in de scharnieren.** In de spleet van elk scharnier en een paar millimeter eromheen: bijna zwart, glanzend, met stof erin.
4. **Roest in vlekken en strepen, niet als sluier.** Onder bouten, lasrupsen en randen een streep in de richting waarin water zou lopen als de arm hangt (naar +X). Grote vlakken (lampplaat, kraag, klem 2, rugplaat) krijgen een eigen tekening.
5. **Meer bereik.** Meet het 10e, 50e en 90e percentiel van de helderheid van het metaal op de sheet en op onze beelden; onze spreiding moet die van de sheet halen.

Het lampje (`kit_lamp_oranje`, `gloei()` in `20_bovenarm.py`) is nagemeten en blijft zoals het is. Alles procedureel en in Cycles, geen afbeeldingen. De laag moet op elk metaalmateriaal werken, wat de vorm ook is, en mag objectnamen en de plaats van een object gebruiken.

De keuringsbeelden maakt `tools/keur_beelden.py` (`RES=960 SAMPLES=48`, één beeld tegelijk met `BEELDEN=hand`, `BEELDEN=schouder`, enzovoort). De standen, de camera's en de lampen blijven zoals ze zijn.

Toets: `python3 tools/bl.py --log logs/v5_kabels.log --extra tools/assembly_check.py,tools/bot_check.py,tools/pose_check.py -- --parts 06,10,20,30,40,50,70 --views none`. De standen moeten schoon blijven.

Meld: per kabel de lengte en wat je wijzigde; per metaalsoort de gemeten kleur en ruwheid, voor en na; de percentielen van de sheet en van onze beelden, voor en na; de paden van je beelden; wat naast de sheet het zwakst blijft.
