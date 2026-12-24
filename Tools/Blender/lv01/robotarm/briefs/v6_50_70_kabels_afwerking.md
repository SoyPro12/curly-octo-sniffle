# Opdracht v6: 50_kabels en 70_afwerking

Bestanden: `parts/50_kabels.py` en `parts/70_afwerking.py`. Beeld: alle vier de uitsneden in `views/`, en `previews/blockout_v6/*_naast.jpg` voor de loop van de kabels. Lees eerst `briefs/v6_algemeen.md` en wat dat bestand je laat lezen; de regels daar gelden ook voor jou, behalve dat jij twee bestanden schrijft en het geheel draait.

De delen 20, 30 en 40 zijn net herbouwd op de omtrek van de sheet (v6). Bijna alles waar je twee bestanden naar verwijzen, heet nu anders of bestaat niet meer (`kraag`, `klem_0` tot `klem_3`, `polsklem_A`, `handblok`, `rugplaat`, `middenhand_*`). Begin met een run van het geheel, lees wat breekt, en lees de drie nieuwe bestanden in `parts/` voor de namen van de objecten.

## Kabels
Op de sheet hangen de kabels ver van de arm: grote, slordige lussen. Bij ons lagen ze tegen het metaal. De loop van A, C en F is op het grijze model uitgezet (`MATEN['hoepel_A']`, `['slang_C']`, `['kabel_F']` in `parts/90_blockout.py`, en de items in `parts.json`); neem die punten over.
- **A**: koperen hoepel, r 0.0035, 266 lang, van `bus_A` boven op de kast naar `bus_A_eind` op band 1, verste punt 84 mm van de armas. Hangt helemaal aan `upperarm_r`. Deuken, een knik, een herstelde plek.
- **B**: van band 1 naar `bus_B_eind` op het basisraam. Laat ze zichtbaar uitbollen (20 tot 30 mm van de bundel).
- **C**: rubberen slang, r 0.0045, 290 lang, van het brugblok naar band 3, verste punt 94 mm. `ob["bones"] = "upperarm_r,lowerarm_r"`. Niet nagegaan op het grijze model: reken na of ze bij 125 graden buigen lang genoeg is (de afstand tussen de twee bussen in die stand, plus de boog om de elleboog) en of ze de romp raakt als de arm hangt. Meld de getallen.
- **D**: de twee dunne draden van band 2 naar polsring A. Laat er één loshangen in een lus.
- **E**: de polsdraden van polsring A naar de busjes op polsring B, met genoeg lengte voor 55 graden kantelen.
- **F**: r 0.0035, 235 lang, van band 2 naar polsring A, verste punt 97 mm.
- Elke kabel eindigt 0.003 in haar bus en loopt nergens door metaal. De bussen staan in `interfaces.kabelbussen`; staat een bus op het gebouwde deel ergens anders, volg dan het gebouwde deel en meld het.

## Afwerking
Drie rondes zei de jury: "het metaal is te schoon", "één sluier over alles". De kleuren per soort zijn intussen bijgesteld naar een meting op de sheet (commentaar boven `SOORT` in `70_afwerking.py`); dat is nog niet gerenderd. Wat moet gebeuren:
1. **Laat het weer werken**: `klemranden()`, de lijst met gewrichten en elke naam die naar een verdwenen object wijst. De blanke sleetzones horen nu waar een band op de buizen zit, in de kogelpan, om de elleboogpen, tussen de twee polsringen en op elke knokkel.
2. **Meet tegen de sheet** met `tools/kleur_meting.py` (lees de kop van dat bestand): het 10e, 50e en 90e percentiel van de helderheid en de gemiddelde kleur per metaalsoort, op de sheet en op onze beelden. Onze spreiding moet die van de sheet halen en de mediaan mag niet lichter zijn dan de sheet.
3. **Vuil dat je ziet van op twee meter**: zwart in elke naad en onder elke plaat die over een andere ligt, roeststrepen onder bouten in de richting waarin water loopt als de arm hangt (naar +X), aangekoekt vet rond de gewrichten. De grote vlakken (lampplaat, de balken van de kast, band 2, de polsringen) krijgen elk een eigen tekening: krassen, een verkleurde plek, een deuk in de normal.
4. **Vijf metalen**: grijs staal, zwaar roestig staal, gewoon roestig staal, messing en koper moeten naast elkaar als vijf metalen lezen; koper en messing met donkergroene aanslag in de naden, spaarzaam.

Het lampje (`kit_lamp_oranje`) is nagemeten en blijft zoals het is; de lens is nu groter. Alles procedureel en in Cycles, geen afbeeldingen.

De keuringsbeelden maakt `tools/keur_beelden.py` (`RES=960 SAMPLES=48`, één beeld tegelijk met `BEELDEN=hand`, `UIT=previews/keur/v6_werk`). Stand, camera's en lampen zijn van de lead: wijzig ze niet, maar zeg het als het licht je metaal plat of bleek maakt.

Toets: `python3 tools/bl.py --log logs/v6_geheel.log --extra tools/assembly_check.py,tools/bot_check.py,tools/pose_check.py -- --parts 06,10,20,30,40,50,70 --views none`, en `DOEL=55 python3 tools/bl.py --log logs/v6_pols.log --extra tools/pols_ruimte.py -- --parts 30,40,50 --views none`. De standen moeten schoon blijven en de pols PASS geven. Een fout die in een deel van een ander zit, herstel je niet: meld ze met de regel uit de log.

Meld: per kabel de lengte, het verste punt van de armas en wat je wijzigde; voor C de getallen bij 125 graden en bij de hangende arm; per metaalsoort de gemeten kleur en ruwheid; de percentielen van de sheet en van onze beelden; de regels `[check]`, `[bot]`, `[pose]` en `[pols]`; de paden van je beelden; wat naast de sheet het zwakst blijft.

## Wat de drie bouwers meldden (24 dec, na hun laatste run)
- **Namen in 20_bovenarm** beginnen met `bovenarm_`: `kast_*`, `basisraam_*`, `band_1_lang`, `band_1_kort`, `band_1_oor_*`, `binnenplaat`, `plaatstrook_*`, `dunne_stang`, `koperen_stang`, `plaatstrip`, `mechaniek_*`. Nieuw materiaal `20_staal_grijs_kast` (soort `staal_grijs`). Bussen: A richting (-0.62, 0.74, -0.26), A_eind (-0.90, 0.30, -0.32), C op het brugblok, richting (0.38, 0.38, 0.84), r 0.0054.
- **Namen in 30_onderarm**: `buis_1/2/3`, `stang_2/3`, `kromme_stang`, `leiding_achter/buiten`, `band_2_kort/voor/achter`, `band_3`, `herstelklem_band`, `polsring_A`, `dwarsplaat`; het materiaal van de polskom heet `30_kom_roest_zwaar`. Bussen: C_eind, F en F_eind op de punten uit `interfaces` (F richting (0.82, 0.49, -0.29); F_eind op stang 2 met een lip naar ring A); D-voeten op (0.3674, -0.0039, -0.0336) en (0.3662, -0.0020, 0.0331), richting +X; D_eind op X 0.512, r 0.020, hoek 200 en 340, richting -X; E op X 0.5132, r 0.0241, hoek 270 en 134, richting +X.
- **40_hand**: de monden van de busjes E liggen in het handsegment op (0.0170, -0.0100, 0.0105) en (0.0170, -0.0100, -0.0145), aan de polskant van de dwarsplaat van ring B, binnen de band. De kabels E moeten door de opening van ring B naar binnen.
- Wat de bouwers zelf zwak vonden en bij jou hoort: koper en messing zijn zonder afwerking te fel en te schoon; band 3 is glad grijs staal waar de sheet roestbruin is; de messing knokkel van de wijsvinger springt eruit; de kast is te oranje; de polskom leest als een gedraaid stuk met groeven (maak ze dicht met vet en vuil).
- Marges om te bewaren: pols 2.1 mm tussen ring A en de duimsteun bij 55 graden; elleboog 8.5 mm tussen band 1 en band 2 bij 125 graden. Kabels mogen daar niet tussen komen.
