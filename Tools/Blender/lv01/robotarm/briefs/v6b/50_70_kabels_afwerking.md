# Opdracht v6b: 50_kabels en 70_afwerking

Bestanden: `parts/50_kabels.py` en `parts/70_afwerking.py`. Lees eerst `briefs/v6b/algemeen.md` en wat dat bestand je laat lezen; jij schrijft twee bestanden en draait het geheel. Je werkmap is `logs/v6b_kabels/`, je beelden komen in `previews/v6b_kabels/`. De delen 20, 30 en 40 zijn zonet aangepast (v6b) en zijn af; jij bent nu de enige die bouwt.

Begin met een run van het geheel en lees wat breekt of niet meer aansluit.

## Kabels
1. **Nieuwe buspunten** (de banden staan nu verder van de bundel): `bus_A_eind` (0.2070, 0.0370, -0.0226), `bus_B` (0.2020, 0.0424, 0.0060), `bus C_eind` voet (0.4640, 0.0271, 0.0182) richting (0, 0.863, 0.506), `D_200` voet (0.3685, -0.0033, -0.0335) en `D_340` voet (0.3678, -0.0042, 0.0349), beide richting +X. Lees de echte plaats bij voorkeur uit het gebouwde busobject. Elke kabel eindigt 0.003 in haar bus.
2. **Minder dunne lijnen in de onderarm.** De juryleden van ronde 4 lazen de onderarm als "een kluwen van draadjes". Van de twee draden D blijft er één (de loshangende lus), dikker (r 0.0022). Geen klemmetjes, wikkels of tape op D en F die van op afstand als losse stipjes lezen; op A en C mag één herstelde plek blijven.
3. **De pols vullen.** Tussen polsring A en polsring B zit nog 16 mm met alleen de kogel: "de arm versmalt tot één punt waar de hand aan bengelt". Op het handdetail van de sheet lopen daar buizen en een dikke gebogen leiding van ring tot ring. Maak van de twee draden E twee dikke leidingen (r 0.0035, koper of rubber) die elk in een boog van 12 tot 18 mm buiten de ringen van polsring A naar polsring B lopen, aan weerszijden van de pols, met genoeg lengte voor 55 graden kantelen bij rol 60 (`ob["bones"] = "lowerarm_r,hand_r"`). Ze eindigen in de bestaande busjes E of in een nieuwe wartel die je zelf op het kabelobject bouwt aan elke kant; wijzig de delen 30 en 40 niet. Reken na dat ze lang genoeg zijn en meld de marge.
4. **Twee open punten van v6**: de eerste 10 mm van kabel A liep door het hoekijzer van de kast (dat is nu een volle strip: controleer en verleg), en de lip bij `bus_F_eind` raakte het eind van kabel F (kort F daar 2 mm in als de lip er nog zit).

## Afwerking
De namen zijn weer veranderd. Niet meer aanwezig: `bovenarm_kast_hoekijzer`, `bovenarm_kast_herstelstrook`, `bovenarm_plaatstrip`, `bovenarm_blind_dopje`, `bovenarm_stang_C`, `bovenarm_band_1_klinknagels`, `bovenarm_plaat_klinknagels`, `bovenarm_ijzerdraad`, `bovenarm_buis_B_klemmen`, en in de onderarm de gaten, happen en klinknagels van de banden, het knelblok en de koppelingen. Nieuw: `bovenarm_kast_staander_achter`, `bovenarm_kast_top_achter`, `bovenarm_lampraam_achter/boven/onder`, `bovenarm_lampraam_bouten`, `bovenarm_lamp_wig`, `bovenarm_lamp_wiglas`, `bovenarm_band_1_kopbouten`; materialen `20_smeed_donker` en `30_smeed_roest_staal`. De plek en de deuk voor `bovenarm_lampplaat` staan nog op de coördinaten van de oude, grote plaat (het paneel is nu X 0.040 tot 0.084, Y -0.026 tot 0.018).

Wat moet gebeuren, in deze volgorde:
1. **De banden donker.** De afwerking legt haar eigen grondkleur over het zwarte smeedstaal van de bouwers, waardoor band 3 en `band_2_kort` roestbruin worden en band 1 als gewoon metaal leest. De bouwer van de onderarm testte: zonder verf en met `(-0.15, 0.10, 0.30)` voor `^(band_2_(kort|voor|achter)|band_3)$` worden ze donker warm bruinzwart en lezen ze als dwarsbanden (`previews/v6b_onderarm/keur3/naast.jpg`). Doe dat, ook voor band 1 (`bovenarm_band_1_lang`, `_kort`, de oren) en het raam van de lamp. Op het beeld van de hele arm moeten band 1, 2 en 3 de drie donkerste dwarsbanden zijn, met blanke randen.
2. **De buizen rustig en lichter dan de banden.** Buis A, B en C en buis 1, 2 en 3 lezen op de sheet als dikke, warme grijsbruine buizen met een smalle glimlijn in de lengte en roest in spikkels. Geen chroom, geen egale roest. Het verschil tussen buis en band moet je op het kleine beeld zien.
3. **Knokkels vangen licht.** De bouwer van de hand: "de knokkels lezen nu als knopen, maar op de sheet vangen ze veel meer licht; de onze blijven donker, vooral van voren". Blanke sleet op de bolle kant van elke knokkel en op de vingertoppen.
4. **De messing huls op buis B** is "het felste vlak van de bovenarm": dof en donker.
5. Laat verder staan wat werkt (roet, vet, strepen, krassen).

Meet met `python3 tools/sheet_meting.py <map>` na een run van `tools/keur_beelden.py` (`RES=960 SAMPLES=48 UIT=previews/keur/v6b_werk`, één of twee beelden tegelijk met `BEELDEN=arm_zij,arm_voor`): de mediaan mag niet lichter zijn dan de sheet (49 tot 58) en het 90e percentiel moet rond 115 tot 128 liggen. Stand, camera's en lampen in `tools/keur_beelden.py` zijn van de lead: wijzig ze niet.

## Toets
`python3 tools/bl.py --log logs/v6b_kabels/geheel.log --extra tools/assembly_check.py,tools/bot_check.py,tools/pose_check.py -- --parts 06,10,20,30,40,50,70 --views none` en `DOEL=55 python3 tools/bl.py --log logs/v6b_kabels/pols.log --extra tools/pols_ruimte.py -- --parts 30,40,50 --views none`. Alles schoon, pols PASS. Een fout in een deel van een ander herstel je niet: meld ze met de regel uit de log.

Hoogstens twee herstelrondes na je eerste volledige versie.

Meld: per kabel de lengte, het verste punt van de armas en wat je wijzigde; voor de polsleidingen de lengte, de grootste afstand tussen hun monden bij 55 graden kantelen en de marge; de regels `[check]`, `[attach]` als er een open is, `[bot]`, `[pose]` en `[check] pols` uit je LAATSTE run; de percentielen per beeld naast de sheet; de paden van je beelden; wat van op afstand nog het zwakst is naast de sheet.
